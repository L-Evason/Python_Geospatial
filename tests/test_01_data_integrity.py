import unittest
import os
import psycopg2

DATABASE_URL = os.getenv('DATABASE_URL')

class TestDataIntegrity(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.conn = psycopg2.connect(DATABASE_URL)
        cls.cur = cls.conn.cursor()

    @classmethod
    def tearDownClass(cls):
        cls.cur.close()
        cls.conn.close()

    def test_no_null_maxspeeds(self):
        """No way should have a NULL maxspeed after fallback assignment."""
        self.cur.execute("""
            SELECT COUNT(*) FROM ways 
            WHERE maxspeed IS NULL 
            AND is_rail = false
        """)
        null_count = self.cur.fetchone()[0]
        self.assertEqual(null_count, 0, f"{null_count} ways have NULL maxspeed")

if __name__ == '__main__':
    unittest.main()