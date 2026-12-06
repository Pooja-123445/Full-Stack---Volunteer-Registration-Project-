import tempfile
import unittest
import sqlite3
from pathlib import Path

from server import initialize_database, list_volunteers, register_volunteer, validate_registration


class VolunteerRegistrationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_dir.name) / "test.sqlite3"
        initialize_database(self.database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_registration_is_normalized_and_persisted(self):
        result = register_volunteer(
            {"name": "  Asha Rao ", "email": " ASHA@example.com ", "interest": "  Weekend tutoring  "},
            self.database,
            now="2026-01-02T03:04:05+00:00",
        )
        self.assertEqual(result["name"], "Asha Rao")
        self.assertEqual(result["email"], "asha@example.com")
        self.assertEqual(result["interest"], "Weekend tutoring")
        self.assertEqual(len(list_volunteers(self.database)), 1)

    def test_invalid_registration_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_registration({"name": " ", "email": "not-an-email", "interest": ""})
        with self.assertRaises(ValueError):
            validate_registration({"name": "Asha", "email": "asha@example.com", "interest": "x" * 501})

    def test_duplicate_email_is_rejected_case_insensitively(self):
        payload = {"name": "Asha", "email": "asha@example.com", "interest": "Tutoring"}
        register_volunteer(payload, self.database)
        with self.assertRaises(sqlite3.IntegrityError):
            register_volunteer({**payload, "email": "ASHA@example.com"}, self.database)

    def test_values_are_stored_as_data_not_sql(self):
        payload = {"name": "Asha'; DROP TABLE volunteers; --", "email": "asha@example.com", "interest": "Community"}
        register_volunteer(payload, self.database)
        self.assertEqual(len(list_volunteers(self.database)), 1)
        self.assertEqual(list_volunteers(self.database)[0]["name"], payload["name"])


if __name__ == "__main__":
    unittest.main()
