import os
import unittest
import psycopg2
from psycopg2.extras import RealDictCursor

DATABASE_URL = os.getenv(
    'DATABASE_URL', 
    'postgresql://map_maker:build_password@db:5432/isochrone'
)

TEST_POSTCODE = "BL0 0RN"
TEST_WAY = (4947502, "Bleakholt Road") # OSM ID raod name Null
EXPECTED_VERTEX_ID = 6183


class TestPostcodeQuery(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.conn = psycopg2.connect(DATABASE_URL)
        cls.cur = cls.conn.cursor(cursor_factory=RealDictCursor)

    @classmethod
    def tearDownClass(cls):
        cls.cur.close()
        cls.conn.close()

    def test_postcode_exists(self):
        """Postcode should exist in the table"""
        self.cur.execute("""
            SELECT postcode
            FROM postcodes
            WHERE postcode = %s
        """, (TEST_POSTCODE,))

        row = self.cur.fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row["postcode"], TEST_POSTCODE)

    def test_postcode_returns_nearest_vertex(self):
        """Postcode should snap to the expected graph vertex"""
        self.cur.execute("""
            SELECT v.id
            FROM postcodes p
            CROSS JOIN LATERAL (
                SELECT id
                FROM ways_vertices_pgr
                ORDER BY p.geom <-> the_geom
                LIMIT 1
            ) v
            WHERE p.postcode = %s
        """, (TEST_POSTCODE,))

        row = self.cur.fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row["id"], EXPECTED_VERTEX_ID)

    def test_postcode_returns_nearest_way(self):
        """Postcode should return the nearest road"""
        self.cur.execute("""
            SELECT
                w.osm_id,
                w.name
            FROM postcodes p
            JOIN ways w
            ON ST_DWithin(p.geom::geography, w.geom::geography, 200)
            WHERE p.postcode = %s
            ORDER BY p.geom <-> w.geom
            LIMIT 1
        """, (TEST_POSTCODE,))

        row = self.cur.fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row["osm_id"], TEST_WAY[0])
        self.assertEqual(row["name"], TEST_WAY[1])