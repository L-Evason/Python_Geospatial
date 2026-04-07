import os
import sys
import time
import requests
import psycopg2
from psycopg2.extras import execute_batch
import json

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://map_maker:build_password@db:5432/isochrone')
REGION = os.getenv('OSM_REGION', 'Greater Manchester')
DEFAULT_WAY_SPEEDS = { # Km per hour
    "motorway": {"walk_speed": None, "cycle_speed": None, "drive_speed": 112, "train_speed": None},
    "motorway_link": {"walk_speed": None, "cycle_speed": None, "drive_speed": 80, "train_speed": None},
    "trunk": {"walk_speed": None, "cycle_speed": None, "drive_speed": 96, "train_speed": None},
    "trunk_link": {"walk_speed": None, "cycle_speed": None, "drive_speed": 72, "train_speed": None},
    "primary": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 96, "train_speed": None},
    "primary_link": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 72, "train_speed": None},
    "secondary": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 80, "train_speed": None},
    "secondary_link": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 64, "train_speed": None},
    "tertiary": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 64, "train_speed": None},
    "tertiary_link": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 56, "train_speed": None},
    "unclassified": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 48, "train_speed": None},
    "residential": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 48, "train_speed": None},
    "living_street": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 20, "train_speed": None},
    "service": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 30, "train_speed": None},
    "track": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 25, "train_speed": None},
    "road": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 48, "train_speed": None},
    "footway": {"walk_speed": 5, "cycle_speed": None, "drive_speed": None, "train_speed": None},
    "path": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": None, "train_speed": None},
    "cycleway": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": None, "train_speed": None},
    "bridleway": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": None, "train_speed": None},
    "pedestrian": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": None, "train_speed": None},
    "steps": {"walk_speed": 2, "cycle_speed": None, "drive_speed": None, "train_speed": None},
    "services": {"walk_speed": 5, "cycle_speed": 20, "drive_speed": 20, "train_speed": None},
    "busway": {"walk_speed": None, "cycle_speed": None, "drive_speed": None, "train_speed": None}, # Assumes no access unless a bus
    "tram": {"walk_speed": None, "cycle_speed": None, "drive_speed": None, "train_speed": 30},
    "light_rail": {"walk_speed": None, "cycle_speed": None, "drive_speed": None, "train_speed": 70},
    "subway": {"walk_speed": None, "cycle_speed": None, "drive_speed": None, "train_speed": 100},
    "rail": {"walk_speed": None, "cycle_speed": None, "drive_speed": None, "train_speed": 115} # Causes fast heritage rail
}

BARRIER_RULES = {
    "bollard": {
        "blocks_car": True,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 0,
        "delay_car": 0
    },
    "cycle_barrier": {
        "blocks_car": True,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 10,
        "delay_car": 0
    },
    "block": {
        "blocks_car": True,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 0,
        "delay_car": 0
    },
    "bus_trap": {
        "blocks_car": True,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 0,
        "delay_car": 0
    },
    "sump_buster": {
        "blocks_car": True,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 0,
        "delay_car": 0
    },
    "motorcycle_barrier": 
    {
        "blocks_car": True,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 2,
        "delay_cycle": 10,
        "delay_car": 0
    },
    "swing_gate": {
        "blocks_car": False,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 15,
        "delay_car": 60
    },
    "turnstile": {
        "blocks_car": True,
        "blocks_cycle": True,
        "blocks_walk": False,
        "delay_walk": 5,
        "delay_cycle": 0,
        "delay_car": 0
    },
    "wicket_gate": {
        "blocks_car": True,
        "blocks_cycle": True,
        "blocks_walk": False,
        "delay_walk": 5,
        "delay_cycle": 0,
        "delay_car": 0
    },
    "stile": {
        "blocks_car": True,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 5,
        "delay_cycle": 25,
        "delay_car": 0
    },
    "sliding_beam": {
        "blocks_car": True,
        "blocks_cycle": True,
        "blocks_walk": True,
        "delay_walk": 0,
        "delay_cycle": 0,
        "delay_car": 0
    },
    "sally_port": {
        "blocks_car": False,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 0,
        "delay_car": 0
    },
    "lift_gate": {
        "blocks_car": False,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 15,
        "delay_car": 60
    },
    "horse_stile": {
        "blocks_car": True,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 15,
        "delay_car": 0
    },
    "kissing_gate": {
        "blocks_car": True,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 0,
        "delay_cycle": 30,
        "delay_car": 0
    },
    "gate": {
        "blocks_car": False,
        "blocks_cycle": False,
        "blocks_walk": False,
        "delay_walk": 3,
        "delay_cycle": 5,
        "delay_car": 10
    }
}

DEFAULT_BARRIER = {
    "blocks_car": True,
    "blocks_cycle": False,
    "blocks_walk": False,
    "delay_walk": 0,
    "delay_cycle": 0,
    "delay_car": 0
}

CACHE_FILE = '/data/osm_cache.json'

def connect_db(retries=5):
    """Connect with retry"""
    for attempt in range(retries):
        try:
            return psycopg2.connect(DATABASE_URL)
        except psycopg2.OperationalError as e:
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)


def download_osm(region):
    """Download ALL land-based transportation"""
    query = f'''
        [out:json][timeout:300];
        area["name"="{region}"]["boundary"="administrative"]->.a;
        (
        way["highway"~"motorway|trunk|primary|secondary|tertiary|unclassified|residential|service|living_street|road|footway|path|cycleway|bridleway|pedestrian|steps"](area.a);
        way["railway"~"rail|light_rail|subway|tram"](area.a);
        node["barrier"~"bollard|gate|lift_gate|cycle_barrier|block|bus_trap|sump_buster|motorcycle_barrier|swing_gate|turnstile|wicket_gate|stile|sliding_beam|sally_port|kissing_gate|horse_stile"](area.a);
        relation["type"="restriction"](area.a);
        );

        (._;>;);
        out tags geom;
    '''
    
    response = requests.post(
        'https://overpass-api.de/api/interpreter',
        data={'data': query},
        timeout=180
    )
    response.raise_for_status()
    return response.json()

def download_or_load_osm(region):
    if os.path.exists(CACHE_FILE):
        print("Loading OSM data from cache...")
        with open(CACHE_FILE) as f:
            return json.load(f)
    
    print("Downloading OSM data...")
    data = download_osm(region)
    
    print("Caching OSM data...")
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    with open(CACHE_FILE, 'w') as f:
        json.dump(data, f)
    
    return data

def mph_to_kph(mph: int) -> int:
    return round(mph * 1.60934)

def determine_access(tags):
    highway = tags.get('highway')
    railway = tags.get('railway')

    highway_defaults = DEFAULT_WAY_SPEEDS.get(
        highway, {"walk_speed": None, "cycle_speed": None, "drive_speed": None}
    )

    railway_defaults = DEFAULT_WAY_SPEEDS.get(
        railway, {"train_speed": None}
    )

    # Ceiling for roads
    type_allows_walk = highway_defaults["walk_speed"] is not None
    type_allows_cycle = highway_defaults["cycle_speed"] is not None
    type_allows_drive = highway_defaults["drive_speed"] is not None

    # Ceiling for rails
    type_allows_train = railway_defaults["train_speed"] is not None

    # Start with defaults
    can_walk = type_allows_walk
    can_cycle = type_allows_cycle
    can_drive = type_allows_drive
    can_train = type_allows_train

    # Railway override
    if railway:
        can_walk = False
        can_cycle = False
        can_drive = False
        can_train = type_allows_train

    # General access tag — restricted by road ceiling
    general_access = tags.get("access")
    if general_access in ("no", "private"):
        can_walk = False
        can_cycle = False
        can_drive = False
        can_train = False
    elif general_access == "yes" and not railway:  # don't override rail defaults
        can_walk = type_allows_walk
        can_cycle = type_allows_cycle
        can_drive = type_allows_drive

    # Mode-specific tags — also restricted by ceiling
    if tags.get("foot") == "no":
        can_walk = False
    elif tags.get("foot") == "yes" and not railway:
        can_walk = type_allows_walk

    if tags.get("bicycle") == "no":
        can_cycle = False
    elif tags.get("bicycle") == "yes" and not railway:
        can_cycle = type_allows_cycle

    if tags.get("motor_vehicle") == "no":
        can_drive = False
    elif tags.get("motor_vehicle") == "yes" and not railway:
        can_drive = type_allows_drive

    return can_walk, can_cycle, can_drive, can_train

def parse_oneway(value):
    if value in ("yes", "true", "1"):
        return True
    return False

def parse_railway_maxspeed(tags):
    railway = tags.get("railway")
    maxspeed = tags.get("maxspeed")

    # Try parsing maxspeed first
    if isinstance(maxspeed, str):
        parts = maxspeed.split()
        try:
            value = int(parts[0])
            if len(parts) > 1 and parts[1].lower() == "mph":
                value = mph_to_kph(value)
            return value  # km/h assumed otherwise
        except ValueError:
            pass  # fallback to default if parsing fails

    # Fallback to default speed for the railway type
    if railway:
        return DEFAULT_WAY_SPEEDS.get(railway, {}).get("train_speed")
    
    return None

def ingest_ways(data, batch_size=5000):
    """Unified ingest for highways and railways, inserting in chunks."""
    print("Connecting to database...")
    conn = connect_db()
    cur = conn.cursor()

    skipped = 0
    batch = []

    insert_query = """
        INSERT INTO ways (
            osm_id, highway_type, is_rail,
            can_walk, can_cycle, can_drive, can_train,
            name, oneway, speed_walk, speed_cycle, speed_drive, speed_train,
            layer, bridge, tunnel, junction,
            priority, source, target, geom
        )
        VALUES (
            %s,%s,%s,
            %s,%s,%s,%s,
            %s,%s,%s,%s,%s,%s,
            %s,%s,%s,%s,
            %s,%s,%s,
            ST_GeomFromText(%s,4326)
        )
    """

    for elem in data.get("elements", []):
        # Skip invalid ways
        if elem.get("type") != "way" or "geometry" not in elem or len(elem["geometry"]) < 2:
            skipped += 1
            continue

        tags = elem.get("tags", {})
        highway_type = tags.get("highway")
        railway_type = tags.get("railway")

        # Skip if neither highway nor railway
        if not highway_type and not railway_type:
            skipped += 1
            continue

        # Determine if rail
        is_rail = bool(railway_type)

        # Access flags and speeds
        if is_rail:
            can_walk = can_cycle = can_drive = False
            can_train = True
            speed_train = parse_railway_maxspeed(tags) or DEFAULT_WAY_SPEEDS.get(railway_type, {}).get("train_speed")
            speed_walk = speed_cycle = speed_drive = None
            way_type = railway_type
            oneway = parse_oneway(tags.get("oneway"))
        else:
            can_walk, can_cycle, can_drive, can_train = determine_access(tags)
            can_train = False
            highway_speeds = DEFAULT_WAY_SPEEDS.get(highway_type, {})
            speed_walk = highway_speeds.get("walk_speed")
            speed_cycle = highway_speeds.get("cycle_speed")

            # Handle driving speed
            osm_maxspeed = tags.get("maxspeed")
            if osm_maxspeed:
                parts = osm_maxspeed.split()
                try:
                    value = int(parts[0])
                    speed_drive = mph_to_kph(value) if len(parts) > 1 and parts[1].lower() == "mph" else value
                except ValueError:
                    speed_drive = highway_speeds.get("drive_speed")
            else:
                speed_drive = highway_speeds.get("drive_speed")

            way_type = highway_type
            oneway = parse_oneway(tags.get("oneway"))

        # Convert geometry to WKT
        wkt = "LINESTRING(" + ",".join(f"{p['lon']} {p['lat']}" for p in elem["geometry"]) + ")"

        batch.append((
            elem["id"], way_type, is_rail,
            can_walk, can_cycle, can_drive, can_train,
            tags.get("name"),
            oneway,
            speed_walk, speed_cycle, speed_drive, speed_train if is_rail else None,
            int(tags.get("layer", 0)),
            tags.get("bridge") not in (None, "no"),
            tags.get("tunnel") not in (None, "no"),
            tags.get("junction"),
            None,  # priority
            None,  # source
            None,  # target
            wkt
        ))

        # Insert in chunks
        if len(batch) >= batch_size:
            execute_batch(cur, insert_query, batch, page_size=1000)
            conn.commit()
            print(f"Inserted {len(batch)} ways...")
            batch.clear()

    # Insert any remaining ways
    if batch:
        execute_batch(cur, insert_query, batch, page_size=1000)
        conn.commit()
        print(f"Inserted final {len(batch)} ways...")

    conn.close()
    print(f"Ingest complete. Skipped {skipped} elements.")

def determine_barrier_access(tags):
    ALLOWED_VALUES = {
        "bicycle": {"yes", "designated", "use_sidepath", "permissive"},
        "foot": {"yes", "designated", "permissive"},
        "car": {"yes", "public", "permissive"}
    }

    # Start with barrier defaults
    barrier_type = tags.get("barrier")
    if barrier_type in BARRIER_RULES:
        barrier_info = BARRIER_RULES[barrier_type].copy()
    else:
        barrier_info = DEFAULT_BARRIER.copy()

    if any(k.endswith(":conditional") for k in tags):
        barrier_info.update({
            "blocks_car": True,
            "blocks_cycle": True,
            "blocks_walk": True,
            "delay_walk_seconds": 0,
            "delay_cycle_seconds": 0,
            "delay_car_seconds": 0
        })
        return barrier_info

    def get_first_tag_value(tags, keys):
        for key in keys:
            if key in tags:
                return tags[key]
        return None

    bicycle_value = get_first_tag_value(tags, ("bicycle", "vehicle", "access"))
    walk_value = get_first_tag_value(tags, ("foot", "access"))
    car_value = get_first_tag_value(tags, ("motorcar", "motor_vehicle", "vehicle", "access"))

    blocks_cycle = bicycle_value not in ALLOWED_VALUES["bicycle"] if bicycle_value else False
    blocks_walk = walk_value not in ALLOWED_VALUES["foot"] if walk_value else False
    blocks_car = car_value not in ALLOWED_VALUES["car"] if car_value else False

    barrier_info["blocks_car"] = blocks_car
    barrier_info["blocks_cycle"] = blocks_cycle
    barrier_info["blocks_walk"] = blocks_walk

    return barrier_info

def get_barrier_type(tags):
    barrier_value = tags.get("barrier")
    if barrier_value in BARRIER_RULES:
        return barrier_value
    return None

def ingest_barrier_data(data):
    print("Connecting...")
    conn = connect_db()
    cur = conn.cursor()

    # Skip if already imported
    cur.execute("SELECT COUNT(*) FROM barriers")
    if cur.fetchone()[0] > 0:
        print("Data already exists, skipping import\n")
        conn.close()
        return

    batch = []
    skipped = 0

    for elem in data["elements"]:
        tags = elem.get("tags", {})
        barrier_type = get_barrier_type(tags)
        if not barrier_type:
            skipped += 1
            continue

        barrier_info = determine_barrier_access(tags)

        # Handle geometry based on element type
        if elem["type"] == "node":
            lon = elem.get("lon")
            lat = elem.get("lat")
            if lon is None or lat is None:
                skipped += 1
                continue

        # Append to batch as POINT(lon lat)
        batch.append((
            barrier_type,
            barrier_info["blocks_car"],
            barrier_info["blocks_cycle"],
            barrier_info["blocks_walk"],
            barrier_info.get("delay_walk", 0),
            barrier_info.get("delay_cycle", 0),
            barrier_info.get("delay_car", 0),
            f"POINT({lon} {lat})"
        ))

    print(f"Inserting {len(batch)} barriers into database...")

    insert_query = """
        INSERT INTO barriers (
            barrier_type,
            blocks_car,
            blocks_cycle,
            blocks_walk,
            delay_walk_seconds,
            delay_cycle_seconds,
            delay_car_seconds,
            geom
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,ST_GeomFromText(%s,4326))
        ON CONFLICT DO NOTHING;
    """

    execute_batch(cur, insert_query, batch, page_size=1000)
    conn.commit()

    print(f"Inserted {len(batch)} barriers")
    print("=== Barrier Import Complete ===")
    conn.close()     

# Ingest turn restrictions
def ingest_turn_restrictions(data):

    '''print("Connecting...")
    conn = connect_db()
    cur = conn.cursor()

    # Skip if already imported
    cur.execute("SELECT COUNT(*) FROM turn_restrictions")
    if cur.fetchone()[0] > 0:
        print("Data already exists, skipping import\n")
        conn.close()
        return

    batch = []
    skipped = 0

    for elem in data["elements"]:
        if elem["type"] != "relation":
            continue

        tags = elem.get("tags", {})
        if tags.get("type") != "restriction":
            continue '''
    
    pass

def create_routing_edges():
    print("Connecting...")
    conn = connect_db()
    cur = conn.cursor()

    try:
        # Skip if already run
        cur.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_name = 'ways_backup'
            )
        """)
        if cur.fetchone()[0]:
            print("Routing edges already created, skipping\n")
            return

        # Improve performance for heavy queries
        cur.execute("SET work_mem = '512MB';")

        print("Creating grid...")
        cur.execute("""
            DROP TABLE IF EXISTS grid CASCADE;
            CREATE TABLE grid AS
            SELECT
                row_number() OVER () AS id,
                g.geom
            FROM ST_SquareGrid(
                0.01,
                (SELECT ST_Envelope(ST_Collect(geom)) FROM ways)
            ) AS g;
        """)

        print("Buffering grid...")
        cur.execute("""
            DROP TABLE IF EXISTS grid_buffered CASCADE;
            CREATE TABLE grid_buffered AS
            SELECT id, ST_Buffer(geom, 0.0005) AS geom -- ~ 50m buffer
            FROM grid;

            CREATE INDEX grid_buffered_geom_idx 
            ON grid_buffered USING GIST(geom);
        """)

        print("Extracting tile edges...")
        cur.execute("""
            DROP TABLE IF EXISTS tile_edges CASCADE;
            CREATE TABLE tile_edges AS
            SELECT
                g.id AS tile_id,
                w.geom
            FROM grid_buffered g
            JOIN ways w
              ON w.geom && g.geom
             AND ST_Intersects(w.geom, g.geom);

            CREATE INDEX tile_edges_geom_idx 
            ON tile_edges USING GIST(geom);
            CREATE INDEX tile_edges_tile_idx 
            ON tile_edges (tile_id);
        """)

        print("Noding per tile...")
        cur.execute("""
            DROP TABLE IF EXISTS noded_tiles CASCADE;
            CREATE TABLE noded_tiles AS
            SELECT
                tile_id,
                (ST_Dump(ST_Node(ST_Collect(geom)))).geom AS geom
            FROM tile_edges
            GROUP BY tile_id;

            CREATE INDEX noded_tiles_geom_idx 
            ON noded_tiles USING GIST(geom);
        """)

        print("Clipping to tile boundaries...")
        cur.execute("""
            DROP TABLE IF EXISTS noded_clipped CASCADE;
            CREATE TABLE noded_clipped AS
            SELECT
                (ST_Dump(ST_Intersection(n.geom, g.geom))).geom AS geom
            FROM noded_tiles n
            JOIN grid g ON n.tile_id = g.id;

            CREATE INDEX noded_clipped_geom_idx 
            ON noded_clipped USING GIST(geom);
        """)

        print("Filtering valid lines...")
        cur.execute("""
            DROP TABLE IF EXISTS noded_clean CASCADE;
            CREATE TABLE noded_clean AS
            SELECT geom
            FROM noded_clipped
            WHERE GeometryType(geom) = 'LINESTRING'
              AND NOT ST_IsEmpty(geom)
              AND ST_Length(geom::geography) > 0.1;

            CREATE INDEX noded_clean_geom_idx 
            ON noded_clean USING GIST(geom);
        """)

        print("Precomputing midpoints...")
        cur.execute("""
            ALTER TABLE noded_clean 
            ADD COLUMN midpt geometry(Point, 4326);

            UPDATE noded_clean
            SET midpt = ST_LineInterpolatePoint(geom, 0.5);

            CREATE INDEX noded_clean_midpt_idx 
            ON noded_clean USING GIST(midpt);
        """)

        print("Reattaching attributes ...")
        cur.execute("""
            DROP TABLE IF EXISTS edges_final CASCADE;

            CREATE TABLE edges_final AS
            SELECT
                row_number() OVER () AS id,
                n.geom,

                -- carried attributes
                w.osm_id,
                w.highway_type,
                w.is_rail,
                w.can_walk,
                w.can_cycle,
                w.can_drive,
                w.can_train,
                w.name,
                w.oneway,
                w.speed_walk,
                w.speed_cycle,
                w.speed_drive,
                w.speed_train,
                w.layer,
                w.bridge,
                w.tunnel,
                w.junction,
                w.priority,

                -- recomputed
                ST_Length(n.geom::geography) AS length_m,

                -- placeholders
                NULL::DOUBLE PRECISION AS cost_walk,
                NULL::DOUBLE PRECISION AS cost_cycle,
                NULL::DOUBLE PRECISION AS cost_drive,
                NULL::DOUBLE PRECISION AS cost_train,
                NULL::DOUBLE PRECISION AS reverse_cost_walk,
                NULL::DOUBLE PRECISION AS reverse_cost_cycle,
                NULL::DOUBLE PRECISION AS reverse_cost_drive,
                NULL::DOUBLE PRECISION AS reverse_cost_train,
                NULL::INTEGER AS source,
                NULL::INTEGER AS target

            FROM noded_clean n

            JOIN LATERAL (
                SELECT w.*
                FROM ways w
                WHERE ST_DWithin(n.midpt, w.geom, 0.00015)
                ORDER BY n.midpt <-> w.geom
                LIMIT 1
            ) w ON TRUE;
        """)

        print("Adding indexes...")
        cur.execute("""
            ALTER TABLE edges_final ADD PRIMARY KEY (id);
            CREATE INDEX edges_final_geom_idx ON edges_final USING GIST(geom);
            CREATE INDEX edges_final_source_idx ON edges_final (source);
            CREATE INDEX edges_final_target_idx ON edges_final (target);
        """)

        print("Swapping tables...")
        cur.execute("ALTER TABLE ways RENAME TO ways_backup;")
        cur.execute("ALTER TABLE edges_final RENAME TO ways;")

        print("Cleaning up...")
        cur.execute("""
            DROP TABLE IF EXISTS grid CASCADE;
            DROP TABLE IF EXISTS grid_buffered CASCADE;
            DROP TABLE IF EXISTS tile_edges CASCADE;
            DROP TABLE IF EXISTS noded_tiles CASCADE;
            DROP TABLE IF EXISTS noded_clipped CASCADE;
            DROP TABLE IF EXISTS noded_clean CASCADE;
        """)

        conn.commit()

        cur.execute("SELECT COUNT(*) FROM ways")
        final_count = cur.fetchone()[0]

        print(f"Created {final_count} routable edges")
        print("=== Routing Edges Complete ===")

    except Exception as e:
        conn.rollback()
        print(f"Error: {e}")
        raise

    finally:
        cur.close()
        conn.close()

def create_routing_topology():
    SNAP_TOLERANCE = 0.00001 # ~1 meter — covers OSM endpoint gaps without merging parallel streets
    
    print("Connecting...")
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM ways WHERE source IS NOT NULL")
    if cur.fetchone()[0] > 0:
        print("Topology already exists, skipping\n")
        conn.close()
        return
    
    cur.execute("DELETE FROM ways WHERE ST_Length(geom::geography) < 1")
    conn.commit()

    print(f"Creating routing topology (snap tolerance: {SNAP_TOLERANCE} degrees / ~{round(SNAP_TOLERANCE * 111000)}m)...")
    cur.execute(f"SELECT pgr_createTopology('ways', {SNAP_TOLERANCE}, 'geom', 'id')")
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM ways_vertices_pgr")
    vertex_count = cur.fetchone()[0]
    print(f"Created {vertex_count} vertices")

    cur.close()
    conn.close()


def ways_cleanup(tile_size=0.01, buffer=0.002, iterations=3):
    """
    Iterative, tile-based cleanup of isolated ways using pgRouting topology.

    Args:
        tile_size: size of each core tile in degrees (~0.01 ≈ 1 km)
        buffer: extra buffer around tile for degree computation (~0.002 ≈ 200 m)
        iterations: number of full passes over all tiles
    """

    conn = connect_db()

    with conn.cursor() as cur:
        # Compute full bounds of the network
        cur.execute("""
            SELECT
                ST_XMin(ext)::double precision,
                ST_YMin(ext)::double precision,
                ST_XMax(ext)::double precision,
                ST_YMax(ext)::double precision
            FROM (SELECT ST_Extent(geom) AS ext FROM ways) t;
        """)
        xmin, ymin, xmax, ymax = cur.fetchone()
        print(f"Network bounds: {xmin}, {ymin} → {xmax}, {ymax}")

        for it in range(iterations):
            print(f"\nIteration {it+1}/{iterations}...")

            cur.execute("""
                WITH grid AS (
                    SELECT
                        ST_MakeEnvelope(x, y, x + %s, y + %s, 4326) AS tile,
                        ST_MakeEnvelope(
                            x - %s, y - %s,
                            x + %s + %s, y + %s + %s,
                            4326
                        ) AS expanded
                    FROM generate_series(%s::numeric, %s::numeric, %s::numeric) AS x,
                         generate_series(%s::numeric, %s::numeric, %s::numeric) AS y
                ),

                -- candidate nodes per tile (inside expanded tile)
                candidate_nodes AS (
                    SELECT v.id AS node_id, g.tile
                    FROM grid g
                    JOIN ways_vertices_pgr v
                      ON ST_Intersects(v.the_geom, g.expanded)
                ),

                -- degree per node in expanded tile
                node_degree AS (
                    SELECT cn.tile, cn.node_id, COUNT(w.id) AS degree
                    FROM candidate_nodes cn
                    LEFT JOIN ways w
                      ON w.source = cn.node_id OR w.target = cn.node_id
                    GROUP BY cn.tile, cn.node_id
                ),

                -- edges fully inside the core tile with both endpoints <2 degree
                to_delete AS (
                    SELECT w.id
                    FROM ways w
                    JOIN grid g ON ST_Intersects(w.geom, g.tile)
                    JOIN node_degree ds ON ds.node_id = w.source AND ds.tile = g.tile
                    JOIN node_degree dt ON dt.node_id = w.target AND dt.tile = g.tile
                    WHERE ds.degree < 2
                      AND dt.degree < 2
                      AND w.is_rail = false
                )

                DELETE FROM ways w
                USING to_delete d
                WHERE w.id = d.id;
            """, (
                # tile and expanded params
                tile_size, tile_size,      # core tile width/height
                buffer, buffer,            # buffer min x/y
                tile_size, buffer,         # buffer max x
                tile_size, buffer,         # buffer max y

                # x series
                xmin, xmax, tile_size,
                # y series
                ymin, ymax, tile_size
            ))

            print(f"Deleted {cur.rowcount} edges in iteration {it+1}")

    conn.commit()
    conn.close()
    print("\nTile-based cleanup complete.")

def compute_costs():
    """
    Computes travel costs (in seconds) for all modes in the ways table.
    Includes walking, cycling, driving, and now train speeds.
    """
    query = """
    UPDATE ways SET
        cost_walk = CASE
            WHEN can_walk AND speed_walk IS NOT NULL
            THEN ST_Length(geom::geography) / (speed_walk * 1000.0 / 3600.0)
            ELSE -1
        END,
        cost_cycle = CASE
            WHEN can_cycle AND speed_cycle IS NOT NULL
            THEN ST_Length(geom::geography) / (speed_cycle * 1000.0 / 3600.0)
            ELSE -1
        END,
        cost_drive = CASE
            WHEN can_drive AND speed_drive IS NOT NULL
            THEN ST_Length(geom::geography) / (speed_drive * 1000.0 / 3600.0)
            ELSE -1
        END,
        cost_train = CASE
            WHEN can_train AND speed_train IS NOT NULL
            THEN ST_Length(geom::geography) / (speed_train * 1000.0 / 3600.0)
            ELSE -1
        END,
        reverse_cost_walk = CASE
            WHEN can_walk AND speed_walk IS NOT NULL
            THEN ST_Length(geom::geography) / (speed_walk * 1000.0 / 3600.0)
            ELSE -1
        END,
        reverse_cost_cycle = CASE
            WHEN can_cycle AND speed_cycle IS NOT NULL AND NOT COALESCE(oneway, false)
            THEN ST_Length(geom::geography) / (speed_cycle * 1000.0 / 3600.0)
            ELSE -1
        END,
        reverse_cost_drive = CASE
            WHEN can_drive AND speed_drive IS NOT NULL AND NOT COALESCE(oneway, false)
            THEN ST_Length(geom::geography) / (speed_drive * 1000.0 / 3600.0)
            ELSE -1
        END,
        reverse_cost_train = CASE
            WHEN can_train AND speed_train IS NOT NULL AND NOT COALESCE(oneway, false)
            THEN ST_Length(geom::geography) / (speed_train * 1000.0 / 3600.0)
            ELSE -1
        END
    """
    print("Connecting to database...")
    conn = None
    try:
        conn = connect_db()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM ways WHERE cost_walk IS NOT NULL")
        if cur.fetchone()[0] > 0:
            print("Costs already computed, skipping\n")
            return
        cur.execute(query)
        conn.commit()
        print("Cost computation complete.")
    except (Exception, psycopg2.DatabaseError) as error:
        if conn:
            conn.rollback()
        print("Error in transaction:", error)
        raise
    finally:
        if conn:
            cur.close()
            conn.close()

def main():

    data = download_or_load_osm(REGION)
    print(f"Downloaded {len(data['elements'])} elements\n")
    
    print("Processing elements...")

    # Old ingestion code
    #print("Inserting highways into the ways table ...")
    #ingest_highway_data(data)

    #print("Inserting railways into the ways table ...")
    #ingest_railway_data(data)

    ingest_ways(data)

    print("Inserting barriers into the barriers table ...")
    ingest_barrier_data(data)

    print("Creating routable roads ...")
    create_routing_edges()

    create_routing_topology()

    ways_cleanup()

    compute_costs()


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)