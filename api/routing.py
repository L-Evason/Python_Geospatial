import json
from database import get_cursor
from models import TravelMode
from models import TimeBand

MODE_TO_COST = {
    TravelMode.walk: ("cost_walk", "reverse_cost_walk"),
    TravelMode.cycle: ("cost_cycle", "reverse_cost_cycle"),
    TravelMode.drive: ("cost_drive", "reverse_cost_drive"),
}

TIME_BANDS = [
    TimeBand.five,
    TimeBand.ten,
    TimeBand.fifteen,
    TimeBand.twenty,
    TimeBand.twenty_five,
    TimeBand.thirty,
]

def get_postcode_id(postcode: str) -> int:
    """Queries postcodes table and returns the id for a given postcode string"""
    query = """
        SELECT id
        FROM postcodes
        WHERE postcode = %s
        LIMIT 1
        """
    with get_cursor() as cur:
        cur.execute(query, (postcode,))
        postcode_id = cur.fetchone()
        if not postcode_id:
            raise ValueError("Unexpected: postcode exists but no id found")
        
        print(postcode_id[0])
        return postcode_id[0]

def get_postcode_vertex(postcode: str, mode: TravelMode) -> int:
    cost_col, _ = MODE_TO_COST[mode]
    query = f"""
        SELECT v.id
        FROM postcodes p
        CROSS JOIN LATERAL (
            SELECT v.id
            FROM ways_vertices_pgr v
            WHERE EXISTS (
                SELECT 1 FROM ways w
                WHERE (w.source = v.id OR w.target = v.id)
                AND w.{cost_col} > 0
            )
            ORDER BY p.geom <-> v.the_geom
            LIMIT 1
        ) v
        WHERE p.postcode = %s
    """
    with get_cursor() as cur:
        cur.execute(query, (postcode,))
        vertex = cur.fetchone()
        if not vertex:
            raise ValueError(f"No connected vertex found for postcode: {postcode}")
        return vertex[0]

def get_reachable_nodes(vertex_id: int, mode: TravelMode, max_seconds: int = 1800) -> list:
    """ 
    Mode determines which cost columns to use (cost_walk, cost_cycle, cost_drive).
    Calls pgr_drivingDistance and returns all rows with node and agg_cost (cumulative travel time in seconds).
    """

    if vertex_id is None:
        raise ValueError("vertex_id cannot be None")
    if not isinstance(mode, TravelMode):
        raise ValueError(f"Invalid mode: {mode}")

    cost_col, reverse_cost_col = MODE_TO_COST[mode]
    # cost_col and reverse_cost_col are from hardcoded MODE_TO_COST dict — not user input
    query = f"""
        SELECT node, agg_cost
        FROM pgr_drivingDistance(
            'SELECT id, source, target,
                    {cost_col} AS cost,
                    {reverse_cost_col} AS reverse_cost
             FROM ways
             WHERE {cost_col} > 0',
            %s,
            %s,
            directed := true
        )
    """
    with get_cursor() as cur:
        cur.execute(query, (vertex_id, max_seconds))
        return cur.fetchall()

def build_isochrone_polygon(vertex_ids: list) -> dict:
    """Takes a list of reachable vertex IDs for a given time band
       Joins against ways_vertices_pgr to get their geometries
       Runs ST_ConcaveHull on the point cloud
       Converts result to GeoJSON with ST_AsGeoJSON
       Returns a dict (the raw GeoJSON geometry)
    """
    if not vertex_ids:
        raise ValueError(f"Unexpected: {vertex_ids} passed as vertex_ids")
    
    print(f"Building polygon for {len(vertex_ids)} vertices: {vertex_ids[:5]}...")

    query = """
        SELECT ST_AsGeoJSON(
            ST_Multi(
                CASE 
                    WHEN ST_NumGeometries(ST_Collect(the_geom)) < 3
                        OR ST_GeometryType(ST_ConvexHull(ST_Collect(the_geom))) != 'ST_Polygon'
                    THEN ST_Buffer(
                        ST_ConvexHull(ST_Collect(the_geom))::geography, 
                        150
                    )::geometry
                    WHEN ST_GeometryType(ST_ConcaveHull(ST_Collect(the_geom), 0.80, false)) = 'ST_Polygon'
                    THEN ST_ConcaveHull(ST_Collect(the_geom), 0.80, false)
                    ELSE ST_Buffer(
                        ST_ConvexHull(ST_Collect(the_geom))::geography,
                        150
                    )::geometry
                END
            )
        )
        FROM ways_vertices_pgr
        WHERE id = ANY(%s)
    """
    with get_cursor() as cur:
        cur.execute(query, (vertex_ids,))
        result = cur.fetchone()
        if not result or not result[0]:
            raise RuntimeError("Failed to build isochrone polygon")
        return json.loads(result[0])
        

def generate_isochrones(postcode: str, mode: TravelMode) -> list:
    """Orchestrates the full pipeline for one mode:
       Calls get_postcode_vertex
       Calls get_reachable_nodes with max 1800 seconds
       Splits results into 6 time bands (≤300s, ≤600s ... ≤1800s)
       Calls build_isochrone_polygon for each band
       Returns a list of 6 dicts ready to build IsochroneFeature objects from
    """

    vertex_id = get_postcode_vertex(postcode, mode)

    all_nodes = get_reachable_nodes(vertex_id, mode)

    bands = []
    for minutes in TIME_BANDS:
        cutoff_seconds = minutes * 60
        band_vertex_ids = [node for node, agg_cost in all_nodes if agg_cost <= cutoff_seconds]

        polygon = build_isochrone_polygon(band_vertex_ids)
        bands.append({
            "minutes": minutes,
            "geom": polygon,
        })
    return bands

def save_isochrones(postcode_id: int, mode: TravelMode, bands: list):
    """Inserts Inserts the 6 generated polygons into the isochrones table
       ON CONFLCT DO NOTHING
       """
    query = """
        INSERT INTO isochrones (postcode_id, mode, minutes, geom)
        VALUES (%s, %s, %s, ST_GeomFromGeoJSON(%s))
        ON CONFLICT DO NOTHING
    """
    with get_cursor() as cur:
        for band in bands:
            cur.execute(query, (
                postcode_id,
                mode.value,
                band["minutes"],
                json.dumps(band["geom"]),
            ))

def get_cached_isochrones(postcode_id: int, mode: TravelMode) -> list | None:
    """Checks if all 6 bands already exist in the isochrones table for this postcode/mode
       Returns the stored polygons if complete, None if any are missing
       Called by main.py before running any routing logic
       """
    query = """
        SELECT minutes, ST_AsGeoJSON(geom)
        FROM isochrones
        WHERE postcode_id = %s AND mode = %s
        ORDER BY minutes
    """
    with get_cursor() as cur:
        cur.execute(query, (postcode_id, mode.value))
        rows = cur.fetchall()

    if len(rows) != len(TIME_BANDS):
        return None

    return [
        {"minutes": row_minutes, "geom": json.loads(geojson)}
        for row_minutes, geojson in rows
    ]