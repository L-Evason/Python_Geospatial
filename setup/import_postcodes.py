import psycopg2
import time
import requests
import os
import sys
from psycopg2.extras import execute_batch

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://map_maker:build_password@db:5432/isochrone')
ONSPD_URL = (
    "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services"
    "/Online_ONS_Postcode_Directory_Live/FeatureServer/0/query"
)

def connect_db(retries=5):
    for attempt in range(retries):
        try:
            return psycopg2.connect(DATABASE_URL)
        except psycopg2.OperationalError:
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)

def load_postcodes():
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM postcodes")
    if cur.fetchone()[0] > 0:
        print("Postcode data already exists, skipping import")
        conn.close()
        return

    # Derive bounding box from loaded road network
    cur.execute("""
        SELECT 
            ST_XMin(ST_Extent(geom)),
            ST_YMin(ST_Extent(geom)),
            ST_XMax(ST_Extent(geom)),
            ST_YMax(ST_Extent(geom))
        FROM ways
    """)
    minx, miny, maxx, maxy = cur.fetchone()
    print(f"Road network bounds: {minx:.4f},{miny:.4f} to {maxx:.4f},{maxy:.4f}")

    print("Fetching postcodes from ONS API...")
    total_inserted = 0
    offset = 0

    while True:
        params = {
            "where": "DOTERM IS NULL",
            "outFields": "pcds,lat,long",
            "geometry": f"{minx},{miny},{maxx},{maxy}",
            "geometryType": "esriGeometryEnvelope",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "resultOffset": offset,
            "resultRecordCount": 2000,
            "f": "json",
        }
        for attempt in range(5):
            try:
                r = requests.get(ONSPD_URL, params=params, timeout=60)
                r.raise_for_status()
                data = r.json()
                break
            except requests.RequestException as e:
                print(f"  Attempt {attempt + 1} failed: {e}")
                if attempt == 4:
                    raise
                time.sleep(2 ** attempt)

        features = data.get("features", [])
        if not features:
            break

        rows = [
            (f["attributes"]["PCDS"], f["attributes"]["LONG"], f["attributes"]["LAT"])
            for f in features
            if f["attributes"].get("LAT", 99.999999) != 99.999999
        ]

        if rows:
            execute_batch(cur, """
                INSERT INTO postcodes (postcode, geom)
                VALUES (%s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))
                ON CONFLICT (postcode) DO NOTHING
            """, rows, page_size=2000)
            conn.commit()
            total_inserted += len(rows)
            print(f"  {total_inserted} postcodes inserted...")

        if len(features) < 2000:
            break

        offset += 2000

    cur.close()
    conn.close()
    print(f"Done. {total_inserted} postcodes inserted.")

def postcode_cleanup():
    print("Connecting...")
    conn = connect_db()
    cur = conn.cursor()

    print("Removing distal postcodes...")
    cur.execute("""
        DELETE FROM postcodes
        WHERE id IN (
            SELECT p.id
            FROM postcodes p
            WHERE NOT EXISTS (
                SELECT 1 FROM ways w
                WHERE ST_DWithin(p.geom, w.geom, 0.005)
                LIMIT 1
            )
        )
    """)
    print(f"✓ Removed {cur.rowcount} distal postcodes")

    conn.commit()
    cur.close()
    conn.close()

if __name__ == "__main__":
    try:
        load_postcodes()
        postcode_cleanup()
    except Exception as e:
        print(f"✗ Error: {e}", flush=True)
        import traceback
        traceback.print_exc()
        sys.exit(1)