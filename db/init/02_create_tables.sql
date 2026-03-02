-- Create ways table for road and path network
CREATE TABLE IF NOT EXISTS ways (
    id SERIAL PRIMARY KEY,
    osm_id BIGINT UNIQUE,
    highway_type TEXT NOT NULL,
    name TEXT,
    oneway TEXT DEFAULT 'no',
    maxspeed TEXT,
    source INTEGER,
    target INTEGER,
    cost DOUBLE PRECISION,
    reverse_cost DOUBLE PRECISION,
    geom GEOMETRY(LineString, 4326) NOT NULL
);

-- create spatial index
CREATE INDEX IF NOT EXISTS ways_geom_index ON ways USING GIST(geom);

-- create pgRouting index
CREATE INDEX IF NOT EXISTS ways_source_idx ON ways (source);
CREATE INDEX IF NOT EXISTS ways_target_idx ON ways (target);
CREATE INDEX IF NOT EXISTS ways_osm_id_idx ON ways (osm_id);

-- create verticies table
CREATE TABLE IF NOT EXISTS ways_vertices_pgr (
    id SERIAL PRIMARY KEY,
    cnt INTEGER,
    chk INTEGER,
    ein INTEGER,
    eout INTEGER,
    the_geom GEOMETRY(Point, 4326)
);

CREATE INDEX IF NOT EXISTS ways_vertices_pgr_geom_idx 
    ON ways_vertices_pgr USING GIST (the_geom);

-- create postcodes table
CREATE TABLE postcodes (
    postcode VARCHAR(10) PRIMARY KEY,
    geom GEOMETRY(Point, 4326)
);

CREATE INDEX idx_postcodes_geom ON postcodes USING GIST(geom);