import os
import sys
import time
import requests
import psycopg2
from psycopg2.extras import execute_batch

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://map_maker:build_password@db:5432/isochrone')
REGION = os.getenv('OSM_REGION', 'Greater Manchester')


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
        [out:json][timeout:180];
        area["name"="{region}"]->.a;
        (
          way["highway"](area.a);
          way["railway"]["railway"~"rail|light_rail|subway|tram"](area.a);
        );
        out geom;
    '''
    
    response = requests.post(
        'https://overpass-api.de/api/interpreter',
        data={'data': query},
        timeout=180
    )
    response.raise_for_status()
    return response.json()


def main():
    
    # Connect to db
    print("Connecting...")
    conn = connect_db()
    cur = conn.cursor()
    
    # Check existing
    cur.execute("SELECT COUNT(*) FROM ways")
    if cur.fetchone()[0] > 0:
        print("Data already exists, skipping import\n")
        conn.close()
        return
    
    # Download
    print("Downloading OSM data...")
    data = download_osm(REGION)
    print(f"✓ Downloaded {len(data['elements'])} elements\n")
    
    # Prepare batch data
    print("Processing elements...")
    batch = []
    skipped = 0
    
    for elem in data['elements']:
        if elem['type'] != 'way' or 'geometry' not in elem:
            continue
        
        if len(elem['geometry']) < 2:
            continue
        
        tags = elem.get('tags', {})
        
        # Determine transport type - EXPLICIT CHECKS
        if 'highway' in tags:
            highway_type = tags['highway']
        elif 'railway' in tags:
            highway_type = tags['railway']
        else:
            skipped += 1
            continue
        
        # Double-check we got a valid value
        if not highway_type or highway_type == '':
            skipped += 1
            continue
        
        wkt = 'LINESTRING(' + ','.join(
            f"{p['lon']} {p['lat']}" for p in elem['geometry']
        ) + ')'
        
        batch.append((
            elem['id'],
            highway_type,
            tags.get('name', ''),
            tags.get('oneway', 'no'),
            tags.get('maxspeed', ''),
            wkt
        ))
    
    print(f"✓ Prepared {len(batch)} ways ({skipped} skipped)\n")
    
    # Batch insert
    print("Inserting into database...")
    insert_query = """
        INSERT INTO ways (osm_id, highway_type, name, oneway, maxspeed, geom)
        VALUES (%s, %s, %s, %s, %s, ST_GeomFromText(%s, 4326))
        ON CONFLICT (osm_id) DO NOTHING
    """
    
    execute_batch(cur, insert_query, batch, page_size=1000)
    conn.commit()
    print(f"✓ Inserted {len(batch)} ways\n")
    
    # Topology
    print("Creating routing topology...")
    cur.execute("SELECT pgr_createTopology('ways', 0.0001, 'geom', 'id')")
    conn.commit()
    
    cur.execute("SELECT COUNT(*) FROM ways_vertices_pgr")
    vertex_count = cur.fetchone()[0]
    print(f"✓ Created {vertex_count} vertices\n")
    
    cur.close()
    conn.close()
    print("=== Import Complete ===")


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"✗ Error: {e}")
        sys.exit(1)