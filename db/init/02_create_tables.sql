CREATE TABLE IF NOT EXISTS ways (
    id SERIAL PRIMARY KEY,
    osm_id BIGINT NOT NULL,
    highway_type TEXT NOT NULL,
    is_rail BOOLEAN NOT NULL,
    can_walk BOOLEAN NOT NULL,
    can_cycle BOOLEAN NOT NULL,
    can_drive BOOLEAN NOT NULL,
    can_train BOOLEAN NOT NULL,
    cost_walk DOUBLE PRECISION,
    cost_cycle DOUBLE PRECISION,
    cost_drive DOUBLE PRECISION,
    cost_train DOUBLE PRECISION,
    reverse_cost_walk DOUBLE PRECISION,
    reverse_cost_cycle DOUBLE PRECISION,
    reverse_cost_drive DOUBLE PRECISION,
    reverse_cost_train DOUBLE PRECISION,
    name TEXT,
    oneway BOOLEAN,
    speed_walk INTEGER,
    speed_cycle INTEGER,
    speed_drive INTEGER,
    speed_train INTEGER,
    layer INTEGER,
    bridge BOOLEAN,
    tunnel BOOLEAN,
    junction TEXT,
    priority DOUBLE PRECISION,
    source INTEGER,
    target INTEGER,
    length_m DOUBLE PRECISION,
    geom GEOMETRY(LineString, 4326) NOT NULL
);

CREATE INDEX IF NOT EXISTS ways_geom_index ON ways USING GIST(geom);
CREATE INDEX IF NOT EXISTS ways_highway_idx ON ways (highway_type);
CREATE INDEX IF NOT EXISTS ways_israil_idx ON ways (is_rail);
CREATE INDEX IF NOT EXISTS ways_source_idx ON ways (source);
CREATE INDEX IF NOT EXISTS ways_target_idx ON ways (target);
CREATE INDEX IF NOT EXISTS ways_osm_id_idx ON ways (osm_id);

CREATE TABLE IF NOT EXISTS turn_restrictions (
    id SERIAL PRIMARY KEY,
    restriction_type TEXT,
    via_node BIGINT,
    from_way BIGINT,
    to_way BIGINT
);

CREATE INDEX IF NOT EXISTS turn_restrictions_from_idx ON turn_restrictions (from_way);
CREATE INDEX IF NOT EXISTS turn_restrictions_to_idx ON turn_restrictions (to_way);

CREATE TABLE IF NOT EXISTS barriers (
    id SERIAL PRIMARY KEY,
    barrier_type TEXT,
    blocks_car BOOLEAN NOT NULL,
    blocks_cycle BOOLEAN NOT NULL,
    blocks_walk BOOLEAN NOT NULL,
    delay_walk_seconds INTEGER,
    delay_cycle_seconds INTEGER,
    delay_car_seconds INTEGER,
    geom GEOMETRY(Point, 4326) NOT NULL
);

CREATE INDEX IF NOT EXISTS barriers_geom_idx ON barriers USING GIST(geom);
CREATE INDEX IF NOT EXISTS barriers_type_idx ON barriers (barrier_type);

CREATE TABLE IF NOT EXISTS postcodes (
    id SERIAL PRIMARY KEY,
    postcode VARCHAR(10) UNIQUE,
    geom GEOMETRY(Point, 4326) NOT NULL
);

CREATE INDEX IF NOT EXISTS postcodes_geom_idx ON postcodes USING GIST(geom);

-- One row per postcode per mode, each storing all 6 time bands
CREATE TABLE IF NOT EXISTS isochrones (
    id SERIAL PRIMARY KEY,
    postcode_id INTEGER NOT NULL REFERENCES postcodes(id) ON DELETE CASCADE,
    mode TEXT NOT NULL CHECK (mode IN ('walk', 'cycle', 'drive')),
    minutes INTEGER NOT NULL CHECK (minutes IN (5, 10, 15, 20, 25, 30)),
    geom GEOMETRY(MultiPolygon, 4326) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE (postcode_id, mode, minutes)
);

CREATE INDEX IF NOT EXISTS isochrones_postcode_idx ON isochrones (postcode_id);
CREATE INDEX IF NOT EXISTS isochrones_mode_idx ON isochrones (mode);
CREATE INDEX IF NOT EXISTS isochrones_geom_idx ON isochrones USING GIST(geom);