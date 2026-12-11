"""
database.py
-----------
All SQLite logic for the Student Feedback Management System.

Responsibilities:
    - Connect to the SQLite database (feedback.db)
    - Create the database and the `feedback` table automatically
    - Validate and insert feedback
    - Retrieve feedback (with optional course filter and name search)
    - Calculate the overall average rating
    - Identify the highest-rated course(s), including ties
    - Build the course-wise rating summary

Every query uses parameterized SQL (the "?" placeholders) so user input
is never pasted directly into an SQL string. This prevents SQL injection.
"""

import os
import sqlite3
from contextlib import contextmanager

# The database file lives next to this script, so the app finds the same
# file no matter which folder you start Streamlit from.
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "feedback.db")

MIN_RATING = 1
MAX_RATING = 5
MAX_NAME_LENGTH = 100
MAX_COMMENT_LENGTH = 1000


class DatabaseError(Exception):
    """Raised when an SQLite operation fails, with a user-friendly message."""


# ---------------------------------------------------------------------------
# Connection and initialization
# ---------------------------------------------------------------------------
@contextmanager
def get_connection():
    """
    Open a connection to feedback.db, commit on success, roll back on error,
    and always close the connection afterwards.

    Usage:
        with get_connection() as conn:
            conn.execute(...)
    """
    try:
        conn = sqlite3.connect(DB_PATH)
    except sqlite3.Error as error:
        raise DatabaseError(f"Could not connect to the database: {error}") from error

    conn.row_factory = sqlite3.Row  # rows behave like dictionaries
    try:
        yield conn
        conn.commit()
    except sqlite3.Error as error:
        conn.rollback()
        raise DatabaseError(f"Database operation failed: {error}") from error
    finally:
        conn.close()


def init_db():
    """Create feedback.db and the feedback table if they do not exist yet."""
    create_table_sql = """
        CREATE TABLE IF NOT EXISTS feedback (
            feedback_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT    NOT NULL,
            course_name  TEXT    NOT NULL,
            rating       INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
            comments     TEXT
        )
    """
    with get_connection() as conn:
        conn.execute(create_table_sql)


# ---------------------------------------------------------------------------
# Validation and insertion
# ---------------------------------------------------------------------------
def clean_text(value):
    """Trim the text and collapse repeated spaces: '  Data   Science ' -> 'Data Science'."""
    if value is None:
        return ""
    return " ".join(str(value).split())


def validate_feedback(student_name, course_name, rating, comments=""):
    """
    Check the submitted values and return a list of error messages.
    An empty list means the input is valid.
    """
    errors = []
    student_name = clean_text(student_name)
    course_name = clean_text(course_name)

    if not student_name:
        errors.append("Student name cannot be empty.")
    elif len(student_name) > MAX_NAME_LENGTH:
        errors.append(f"Student name must be at most {MAX_NAME_LENGTH} characters.")

    if not course_name:
        errors.append("Course name cannot be empty.")
    elif len(course_name) > MAX_NAME_LENGTH:
        errors.append(f"Course name must be at most {MAX_NAME_LENGTH} characters.")

    # bool is a subclass of int in Python, so exclude it explicitly
    if not isinstance(rating, int) or isinstance(rating, bool) or not (
        MIN_RATING <= rating <= MAX_RATING
    ):
        errors.append(f"Rating must be a whole number between {MIN_RATING} and {MAX_RATING}.")

    if comments and len(comments.strip()) > MAX_COMMENT_LENGTH:
        errors.append(f"Comments must be at most {MAX_COMMENT_LENGTH} characters.")

    return errors


def _match_existing_course(conn, course_name):
    """
    If a course with the same name (ignoring upper/lower case) already exists,
    reuse its spelling so 'python programming' and 'Python Programming'
    are counted as the same course.
    """
    row = conn.execute(
        "SELECT course_name FROM feedback WHERE LOWER(course_name) = LOWER(?) LIMIT 1",
        (course_name,),
    ).fetchone()
    return row["course_name"] if row else course_name


def insert_feedback(student_name, course_name, rating, comments=""):
    """
    Validate and save one feedback record.
    Returns the new feedback_id. Raises ValueError if the input is invalid.
    """
    errors = validate_feedback(student_name, course_name, rating, comments)
    if errors:
        raise ValueError(" ".join(errors))

    student_name = clean_text(student_name)
    course_name = clean_text(course_name)
    comments = (comments or "").strip()

    with get_connection() as conn:
        course_name = _match_existing_course(conn, course_name)
        cursor = conn.execute(
            """
            INSERT INTO feedback (student_name, course_name, rating, comments)
            VALUES (?, ?, ?, ?)
            """,
            (student_name, course_name, rating, comments),
        )
        return cursor.lastrowid


# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------
def get_feedback(course_filter=None, name_search=None, limit=None):
    """
    Return feedback records as a list of dictionaries, newest first.

    course_filter : exact course name, or None for all courses
    name_search   : part of a student name (case-insensitive), or None
    limit         : maximum number of rows, or None for all rows
    """
    query = """
        SELECT feedback_id, student_name, course_name, rating, comments
        FROM feedback
    """
    conditions = []
    params = []

    if course_filter:
        conditions.append("course_name = ?")
        params.append(course_filter)

    search_text = clean_text(name_search)
    if search_text:
        # Escape LIKE wildcards so a search for "50%" is treated literally
        escaped = (
            search_text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        conditions.append("student_name LIKE ? ESCAPE '\\'")
        params.append(f"%{escaped}%")

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    # feedback_id increases with every insert, so the highest ID is the newest
    query += " ORDER BY feedback_id DESC"

    if limit is not None:
        query += " LIMIT ?"
        params.append(int(limit))

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def get_courses():
    """Return a sorted list of distinct course names."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT DISTINCT course_name FROM feedback ORDER BY course_name COLLATE NOCASE"
        ).fetchall()
    return [row["course_name"] for row in rows]


def get_total_feedback_count():
    """Return the total number of feedback records."""
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]


# ---------------------------------------------------------------------------
# Analytics (all values are calculated from the stored records)
# ---------------------------------------------------------------------------
def get_average_rating():
    """Return the overall average rating, or None when there is no feedback."""
    with get_connection() as conn:
        average = conn.execute("SELECT AVG(rating) FROM feedback").fetchone()[0]
    return round(average, 2) if average is not None else None


def get_highest_rated_courses():
    """
    Return (list_of_course_names, average_rating) for the course(s) with the
    highest average rating. All tied courses are returned.
    Returns ([], None) when there is no feedback.
    """
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT course_name, ROUND(AVG(rating), 2) AS avg_rating
            FROM feedback
            GROUP BY course_name
            """
        ).fetchall()

    if not rows:
        return [], None

    best_average = max(row["avg_rating"] for row in rows)
    best_courses = sorted(
        (row["course_name"] for row in rows if row["avg_rating"] == best_average),
        key=str.lower,
    )
    return best_courses, best_average


def get_course_summary():
    """
    Return one dictionary per course with:
        course_name, total_feedback, average_rating,
        and the count of each rating from 1 to 5 (stars_1 ... stars_5).
    Sorted by average rating (highest first).
    """
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                course_name,
                COUNT(*)                                  AS total_feedback,
                ROUND(AVG(rating), 2)                     AS average_rating,
                SUM(CASE WHEN rating = 1 THEN 1 ELSE 0 END) AS stars_1,
                SUM(CASE WHEN rating = 2 THEN 1 ELSE 0 END) AS stars_2,
                SUM(CASE WHEN rating = 3 THEN 1 ELSE 0 END) AS stars_3,
                SUM(CASE WHEN rating = 4 THEN 1 ELSE 0 END) AS stars_4,
                SUM(CASE WHEN rating = 5 THEN 1 ELSE 0 END) AS stars_5
            FROM feedback
            GROUP BY course_name
            ORDER BY average_rating DESC, course_name COLLATE NOCASE
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_rating_distribution():
    """Return a dictionary {1: count, 2: count, ..., 5: count} across all feedback."""
    distribution = {rating: 0 for rating in range(MIN_RATING, MAX_RATING + 1)}
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT rating, COUNT(*) AS total FROM feedback GROUP BY rating"
        ).fetchall()
    for row in rows:
        distribution[row["rating"]] = row["total"]
    return distribution
