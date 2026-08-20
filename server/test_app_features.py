import unittest

from app import YEAR_OPTIONS, ROOM_OPTIONS, init_db


class AppFeatureTests(unittest.TestCase):
    def test_year_and_room_options_are_available(self):
        self.assertIn("2nd Year", YEAR_OPTIONS)
        self.assertIn("3rd Year", YEAR_OPTIONS)
        self.assertIn("Final Year", YEAR_OPTIONS)
        self.assertIn("Staff", YEAR_OPTIONS)
        self.assertEqual(len(ROOM_OPTIONS), 12)

    def test_database_initialization(self):
        init_db()
        self.assertTrue(True)


if __name__ == "__main__":
    unittest.main()
