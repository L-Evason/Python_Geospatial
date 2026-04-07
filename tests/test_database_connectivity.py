import unittest
import os
import psycopg2

DATABASE_URL = os.getenv(
    'DATABASE_URL', 
    'postgresql://map_maker:build_password@db:5432/isochrone'
)

class TestDBConnectivity(unittest.TestCase):

    def setUp(self):
        self.conn = psycopg2.connect(DATABASE_URL)
    
    def tearDown(self):
        self.conn.close()

    def test_can_connect(self):
        self.assertIsNotNone(self.conn) 