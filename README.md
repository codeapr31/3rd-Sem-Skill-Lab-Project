# 🎓 Student Feedback Management System

A Python, Streamlit and SQLite web app where students submit course feedback and faculty view and analyse it. Each entry (name, course, a 1–5 rating and comments) is validated and stored permanently in an SQLite database.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.50%2B-FF4B4B?logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-16%20passing-brightgreen)

![Dashboard](screenshots/dashboard.png)

---

## ✨ Features

| Feature | What it does |
|---|---|
| **Submit Feedback** | Form with student name, course name, a 1–5 star rating and comments. Invalid input is rejected with clear error messages. |
| **View Feedback** | All records in a table, newest first, with a course filter and a student-name search. |
| **Average Rating** | Overall average rating out of 5, shown as a metric card. |
| **Highest-Rated Course** | The course with the best average rating. If courses tie, all of them are shown. |
| **Course-wise Summary** | Each course's total feedback, average rating and number of 1★–5★ ratings, with bar charts. |
| **Dashboard** | Key statistics, recent feedback and a course rating overview on one page. |

Other details:
- Data is stored permanently in `feedback.db` and survives app restarts.
- Every statistic is calculated from the database. Nothing is hardcoded.
- All SQL queries use parameters (`?` placeholders), which prevents SQL injection.
- Course names are matched without regard to case, so `python programming` is saved under the existing `Python Programming`.

---

## 📸 Screenshots

### Submit feedback
| Validation error | Saved successfully |
|---|---|
| ![Validation error](screenshots/validation-error.png) | ![Feedback saved](screenshots/submit-success.png) |

### View feedback records
![View feedback](screenshots/view-feedback.png)

| Search by student name | Filter by course |
|---|---|
| ![Search](screenshots/search.png) | ![Filter](screenshots/filter.png) |

### Analytics
![Analytics](screenshots/analytics.png)

![Course-wise charts](screenshots/charts.png)

### First run (empty database)
![Empty state](screenshots/empty-state.png)

---

## 🛠️ Tech Stack

- **Python 3.10+**
- **Streamlit**: web interface, metric cards, tables and charts
- **SQLite**: database, accessed through Python's built-in `sqlite3` module
- **pandas** and **Altair**: tables and charts (both installed with Streamlit)

---

## 📁 Project Structure

```
student_feedback_system/
├── app.py                 # Streamlit user interface (4 pages)
├── database.py            # All SQLite logic: create, insert, query, analytics
├── requirements.txt       # Python dependencies
├── tests/
│   └── test_database.py   # 16 automated tests (unittest)
├── screenshots/           # Images used in this README
├── .streamlit/
│   └── config.toml        # Light navy/blue theme
└── feedback.db            # Created automatically on first run (not committed)
```

---

## 🚀 Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/student-feedback-system.git
cd student-feedback-system
```

### 2. Create and activate a virtual environment

**Windows**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the app
```bash
streamlit run app.py
```
The app opens at **http://localhost:8501**. `feedback.db` is created automatically the first time it runs.

> **Windows tip:** if you see *"An Application Control policy has blocked this file"*, run `python -m streamlit run app.py` instead. It's the same command, started through Python.

---

## 🗄️ Database Design

**Database:** `feedback.db`  **Table:** `feedback`

| Column | Type | Description |
|---|---|---|
| `feedback_id` | INTEGER PRIMARY KEY AUTOINCREMENT | Unique ID |
| `student_name` | TEXT NOT NULL | Student's name |
| `course_name` | TEXT NOT NULL | Course name |
| `rating` | INTEGER NOT NULL, CHECK 1–5 | Rating from 1 to 5 |
| `comments` | TEXT | Optional comments |

```sql
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    student_name TEXT    NOT NULL,
    course_name  TEXT    NOT NULL,
    rating       INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comments     TEXT
);
```

<details>
<summary>Database created and populated (terminal check)</summary>

![Database](screenshots/database.png)
</details>

---

## ✅ Testing

### Automated tests
`tests/test_database.py` contains **16 tests** written with Python's built-in `unittest` module, so nothing extra needs to be installed. Each test runs against its own temporary database, so your real `feedback.db` is never touched.

```bash
python -m unittest discover -s tests -v
```

Output:
```
test_course_wise_summary ... ok
test_highest_rated_course_single_winner ... ok
test_highest_rated_course_with_tie ... ok
test_overall_average_rating ... ok
test_data_persists_after_restart ... ok
test_empty_database ... ok
test_course_names_are_matched_ignoring_case ... ok
test_empty_course_name_is_rejected ... ok
test_empty_student_name_is_rejected ... ok
test_invalid_ratings_are_rejected ... ok
test_ratings_1_and_5_are_accepted ... ok
test_valid_feedback_is_saved ... ok
test_filter_by_course ... ok
test_newest_feedback_first ... ok
test_search_by_student_name ... ok
test_sql_injection_is_treated_as_text ... ok

----------------------------------------------------------------------
Ran 16 tests in 0.058s

OK
```

### Sample test data

| # | Student | Course | Rating | Comments |
|---|---|---|---|---|
| 1 | Aarav Kumar | Python Programming | 5 | Excellent hands-on labs |
| 2 | Priya Sharma | Python Programming | 4 | Good pace |
| 3 | Rohan Verma | Data Structures | 3 | Needs more examples |
| 4 | Sneha Iyer | Data Structures | 1 | Too fast |
| 5 | Karthik Rao | Database Systems | 5 | Great projects |
| 6 | Ananya Nair | Database Systems | 4 | *(blank)* |

**Expected results:** overall average = 22 / 6 = **3.67**. Course averages: Python Programming **4.50**, Database Systems **4.50**, Data Structures **2.00**. Highest-rated course: **tie** between Database Systems and Python Programming at 4.50.

### Test cases

These were checked through the app's interface as well as the automated tests.

| # | Scenario | Input / Action | Expected Result | Status |
|---|---|---|---|---|
| 1 | Submit valid feedback | Aarav Kumar, Python Programming, 5 | Success message, record saved | ✅ Pass |
| 2 | Empty student name | Name left blank | "Student name cannot be empty.", nothing saved | ✅ Pass |
| 3 | Empty course name | Course left blank | "Course name cannot be empty.", nothing saved | ✅ Pass |
| 4 | Ratings of 1 and 5 | Records 4 and 5 | Both saved and shown correctly | ✅ Pass |
| 5 | Invalid rating | 0, 6, none selected | Rejected with an error | ✅ Pass |
| 6 | View all feedback | Open View Feedback | 6 rows, newest (ID 6) first | ✅ Pass |
| 7 | Search by name | Search `priya` | 1 row: Priya Sharma | ✅ Pass |
| 8 | Filter by course | Select Data Structures | 2 rows | ✅ Pass |
| 9 | Overall average | Open Dashboard | 3.67 / 5 | ✅ Pass |
| 10 | Highest-rated course | Open Analytics | Tie: Database Systems and Python Programming (4.50) | ✅ Pass |
| 11 | Course-wise summary | Open Analytics | Totals, averages and 1★–5★ counts correct | ✅ Pass |
| 12 | Data persistence | Restart the app | All records still there | ✅ Pass |
| 13 | Empty database | Delete `feedback.db`, restart | 0 / N/A values and a "no feedback" message, no errors | ✅ Pass |
| 14 | SQL injection | Search `' OR 1=1 --` | No rows returned, no error | ✅ Pass |
| 15 | Course name case | Submit `python programming` | Saved under existing `Python Programming` | ✅ Pass |

---

## 📄 License

This project was built for the Skill Lab assessment (AI-Assisted Software Engineering) at Ramaiah Institute of Technology. You're free to use it for learning.
