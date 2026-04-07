import os
import unittest
from fastapi import FastAPI
import requests

API_URL = os.getenv('API_URL', 'http://api:8000')

VALID_POSTCODE = "BL9 6NW"
INVALID_POSTCODE = "INVALID"
VALID_MODES = ["walk", "cycle", "drive"]
TIME_BANDS = [5, 10, 15, 20, 25, 30]

class TestHealthEndPoint(unittest.TestCase):
    def test_health_returns_200(self):
        """Health endpoint should return 200"""
        response = requests.get(f"{API_URL}/health")
        self.assertEqual(response.status_code, 200)

    def test_health_returns_db_status(self):
        """Health endpoint should confirm db connectivity"""
        response = requests.get(f"{API_URL}/health")
        body = response.json()
        self.assertIn("db", body)
        self.assertEqual(body["db"], "ok")

class TestIsochroneEndpoint(unittest.TestCase):
    def _post(self, payload):
        return requests.post(f"{API_URL}/isochrone", json=payload)

    def test_invalid_postcode_returns_422(self):
        response = self._post({
            "postcode": INVALID_POSTCODE,
            "mode": "walk",
            "max_minutes": 30
        })
        self.assertEqual(response.status_code, 422)