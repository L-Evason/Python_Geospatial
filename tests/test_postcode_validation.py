import unittest
import re

VALID_POSTCODES = ["BL9 6NW", "EC1A 1BB", "W1A 0AX", "M1 1AE", "B1 1BB"]
INVALID_POSTCODES = ["INVALID", "12345", "", "XYZ ABC", "SW1A1AAAA"]

POSTCODE_REGEX = "^([A-Za-z][A-Ha-hJ-Yj-y]?[0-9][A-Za-z0-9]? ?[0-9][A-Za-z]{2}|[Gg][Ii][Rr] ?0[Aa]{2})$" # Does not enforce central space char

class TestUserInput(unittest.TestCase):

    def test_valid_postcode(self):
        """Each valid postcode must match the regex."""
        for postcode in VALID_POSTCODES:
             with self.subTest(postcode=postcode):
                self.assertRegex(postcode, POSTCODE_REGEX)
        
    def test_invalid_postcodes(self):
        """Each invalid postcode must NOT match."""
        for postcode in INVALID_POSTCODES:
            with self.subTest(postcode=postcode):
                self.assertNotRegex(postcode, POSTCODE_REGEX)

    def test_postcode_normalisation(self):
        """Strip and upper-case before validating."""
        raw = "  sw1a 1aa  "
        normalised = raw.strip().upper()
        self.assertRegex(normalised, POSTCODE_REGEX)