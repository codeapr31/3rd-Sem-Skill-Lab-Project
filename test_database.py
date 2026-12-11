"""
Automated tests for database.py using Python's built-in unittest module.

Each test runs against a fresh temporary database, so your real feedback.db
is never touched.

Run from the project folder with:
    python -m unittest discover -s tests -v
"""

import importlib
import os
import sys
import tempfile
import unittest

# Make database.py importable when tests are run from the project folder
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import database as db  # noqa: E402

SAMPLE_DATA = [
    ("Aarav Kumar", "Python Programming", 5, "Excellent hands-on labs"),
    ("Priya Sharma", "Python Programming", 4, "Good pace"),
    ("Rohan Verma", "Data Structures", 3, "Needs more examples"),
    ("Sneha Iyer", "Data Structures", 1, "Too fast"),
    ("Karthik Rao", "Database Systems", 5, "Great projects"),
    ("Ananya Nair", "Database Systems", 4, ""),
]


class DatabaseTestCase(unittest.TestCase):
    """Creates a temporary database before every test."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_path = db.DB_PATH
        db.DB_PATH = os.path.join(self.temp_dir.name, "feedback.db")
        db.init_db()

    def tearDown(self):
        db.DB_PATH = self.original_path
        self.temp_dir.cleanup()

    def add_sample_data(self):
        for record in SAMPLE_DATA:
            db.insert_feedback(*record)


class TestSubmitFeedback(DatabaseTestCase):
    def test_valid_feedback_is_saved(self):
        feedback_id = db.insert_feedback("Aarav Kumar", "Python Programming", 5, "Great")
        self.assertEqual(feedback_id, 1)
        self.assertEqual(db.get_total_feedback_count(), 1)

    def test_empty_student_name_is_rejected(self):
        self.assertEqual(
            db.validate_feedback("   ", "Python Programming", 4),
            ["Student name cannot be empty."],
        )
        with self.assertRaises(ValueError):
            db.insert_feedback("", "Python Programming", 4)
        self.assertEqual(db.get_total_feedback_count(), 0)

    def test_empty_course_name_is_rejected(self):
        self.assertEqual(
            db.validate_feedback("Aarav Kumar", "", 4),
            ["Course name cannot be empty."],
        )

    def test_ratings_1_and_5_are_accepted(self):
        db.insert_feedback("Sneha Iyer", "Data Structures", 1)
        db.insert_feedback("Karthik Rao", "Database Systems", 5)
        ratings = sorted(r["rating"] for r in db.get_feedback())
        self.assertEqual(ratings, [1, 5])

    def test_invalid_ratings_are_rejected(self):
        for bad_rating in (0, 6, None, True, "5"):
            with self.subTest(rating=bad_rating):
                self.assertTrue(db.validate_feedback("Aarav", "Python", bad_rating))

    def test_course_names_are_matched_ignoring_case(self):
        db.insert_feedback("Aarav Kumar", "Python Programming", 5)
        db.insert_feedback("Priya Menon", "  python   programming ", 3)
        self.assertEqual(db.get_courses(), ["Python Programming"])


class TestViewFeedback(DatabaseTestCase):
    def test_newest_feedback_first(self):
        self.add_sample_data()
        ids = [r["feedback_id"] for r in db.get_feedback()]
        self.assertEqual(ids, [6, 5, 4, 3, 2, 1])

    def test_search_by_student_name(self):
        self.add_sample_data()
        results = db.get_feedback(name_search="priya")
        self.assertEqual([r["student_name"] for r in results], ["Priya Sharma"])

    def test_filter_by_course(self):
        self.add_sample_data()
        results = db.get_feedback(course_filter="Data Structures")
        self.assertEqual(len(results), 2)

    def test_sql_injection_is_treated_as_text(self):
        self.add_sample_data()
        self.assertEqual(db.get_feedback(name_search="' OR 1=1 --"), [])
        self.assertEqual(db.get_total_feedback_count(), 6)


class TestAnalytics(DatabaseTestCase):
    def test_overall_average_rating(self):
        self.add_sample_data()
        self.assertEqual(db.get_average_rating(), 3.67)  # 22 / 6

    def test_highest_rated_course_with_tie(self):
        self.add_sample_data()
        courses, average = db.get_highest_rated_courses()
        self.assertEqual(courses, ["Database Systems", "Python Programming"])
        self.assertEqual(average, 4.5)

    def test_highest_rated_course_single_winner(self):
        self.add_sample_data()
        db.insert_feedback("Meera", "Python Programming", 5)
        courses, average = db.get_highest_rated_courses()
        self.assertEqual(courses, ["Python Programming"])
        self.assertEqual(average, 4.67)

    def test_course_wise_summary(self):
        self.add_sample_data()
        summary = {row["course_name"]: row for row in db.get_course_summary()}
        data_structures = summary["Data Structures"]
        self.assertEqual(data_structures["total_feedback"], 2)
        self.assertEqual(data_structures["average_rating"], 2.0)
        self.assertEqual(
            [data_structures[f"stars_{n}"] for n in range(1, 6)], [1, 0, 1, 0, 0]
        )


class TestEdgeCases(DatabaseTestCase):
    def test_empty_database(self):
        self.assertEqual(db.get_total_feedback_count(), 0)
        self.assertIsNone(db.get_average_rating())
        self.assertEqual(db.get_highest_rated_courses(), ([], None))
        self.assertEqual(db.get_course_summary(), [])
        self.assertEqual(db.get_feedback(), [])

    def test_data_persists_after_restart(self):
        self.add_sample_data()
        # Simulate restarting the app: reload the module and reconnect
        db_path = db.DB_PATH
        importlib.reload(db)
        db.DB_PATH = db_path
        db.init_db()
        self.assertEqual(db.get_total_feedback_count(), 6)


if __name__ == "__main__":
    unittest.main()
