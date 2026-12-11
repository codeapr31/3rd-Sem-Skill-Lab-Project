# Student Feedback Management System

A web-based application where students submit feedback about their courses, and users can view, search, filter and analyse that feedback. Built with **Python**, **Streamlit** and **SQLite**.

---

## 1. Requirement Analysis

The application has to let students submit course feedback and turn that feedback into useful statistics. All data must be stored permanently in SQLite.

| Module | File | What it does |
|---|---|---|
| Database layer | `database.py` | Connects to `feedback.db`, creates the table, validates and inserts feedback, retrieves records, calculates all statistics |
| User interface | `app.py` | Sidebar navigation, Dashboard, Submit Feedback form, View Feedback table, Analytics page |
| Theme | `.streamlit/config.toml` | Forces a light theme with navy and blue accents |

Mapping of the five functional requirements:

| Feature | Where it is implemented |
|---|---|
| 1. Submit Feedback | `show_submit_feedback()` in app.py → `validate_feedback()` and `insert_feedback()` in database.py |
| 2. View Feedback Records | `show_view_feedback()` → `get_feedback(course_filter, name_search)` |
| 3. Average Rating | `get_average_rating()`, shown as a metric card on Dashboard and Analytics |
| 4. Highest-Rated Course | `get_highest_rated_courses()` (returns **all** tied courses) |
| 5. Course-wise Rating Summary | `get_course_summary()` → summary table plus two bar charts on Analytics |

---

## 2. Features

- **Dashboard**: total feedback, overall average rating, number of unique courses, highest-rated course, the 5 most recent submissions and a course rating bar chart.
- **Submit Feedback**: student name, course name, star rating (1–5) and comments, with validation and success/error messages.
- **View Feedback**: all records newest first, a course filter, a search by student name, and a message when nothing is found.
- **Analytics**: overall average (metric card), highest-rated course with tie handling, course-wise summary table (total, average and 1★–5★ counts), an average-rating bar chart, a rating-distribution stacked bar chart and an overall rating distribution chart.
- Data stays saved in `feedback.db` after the app is restarted.
- All statistics are calculated from the database, with nothing hardcoded.
- Parameterized SQL queries throughout, to prevent SQL injection.
- Course names are matched without regard to case, so `python programming` is saved as the existing `Python Programming` and the two aren't counted as separate courses.

---

## 3. Project Structure

```
student_feedback_system/
│
├── app.py                 # Streamlit user interface
├── database.py            # SQLite database logic
├── requirements.txt       # Python dependencies
├── README.md              # This file
├── .streamlit/
│   └── config.toml        # Light navy/blue theme
├── feedback.db            # Created automatically on first run
│
└── venv/                  # Virtual environment (you create this)
```

---

## 4. Database Design

**Database file:** `feedback.db` (created automatically next to `database.py`)

**Table:** `feedback`

| Column | Data Type | Description |
|---|---|---|
| feedback_id | INTEGER PRIMARY KEY AUTOINCREMENT | Unique feedback ID |
| student_name | TEXT NOT NULL | Name of the student |
| course_name | TEXT NOT NULL | Name of the course |
| rating | INTEGER NOT NULL | Rating from 1 to 5 (also enforced by `CHECK (rating BETWEEN 1 AND 5)`) |
| comments | TEXT | Student comments (optional) |

```sql
CREATE TABLE IF NOT EXISTS feedback (
    feedback_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    student_name TEXT    NOT NULL,
    course_name  TEXT    NOT NULL,
    rating       INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comments     TEXT
);
```

**How it works:**
- `init_db()` runs every time the app loads. `sqlite3.connect()` creates the file if it is missing, and `CREATE TABLE IF NOT EXISTS` creates the table only once.
- "Newest first" uses `ORDER BY feedback_id DESC`, because AUTOINCREMENT IDs always increase.
- Every query uses `?` placeholders, for example:
  `INSERT INTO feedback (student_name, course_name, rating, comments) VALUES (?, ?, ?, ?)`
- `get_connection()` commits on success, rolls back on error, always closes the connection and turns `sqlite3.Error` into a readable `DatabaseError` message that the UI shows.

**Key analytics queries:**
- Overall average: `SELECT AVG(rating) FROM feedback`
- Per-course average: `SELECT course_name, ROUND(AVG(rating), 2) FROM feedback GROUP BY course_name`
- Rating distribution: `SUM(CASE WHEN rating = 1 THEN 1 ELSE 0 END)` … for each star value, grouped by course.

---

## 5. Setup and Execution (Windows + VS Code)

1. Open the `student_feedback_system` folder in VS Code (**File → Open Folder**).
2. Open a terminal (**Terminal → New Terminal**) and run:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

3. The app opens in your browser at `http://localhost:8501`. To stop it, press `Ctrl + C` in the terminal.

**Troubleshooting**
- *"running scripts is disabled on this system"* when activating in PowerShell: run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or switch the VS Code terminal to **Command Prompt**.
- *`python` not found*: install Python 3.10+ from python.org and tick **Add Python to PATH**, or use `py -m venv venv`.
- In VS Code, choose the interpreter `venv\Scripts\python.exe` (Ctrl+Shift+P → *Python: Select Interpreter*).
- To start with an empty database, stop the app and delete `feedback.db`. It will be recreated.

---

## 6. Testing

### Sample test data

Enter these records in order through **Submit Feedback**:

| # | Student Name | Course Name | Rating | Comments |
|---|---|---|---|---|
| 1 | Aarav Kumar | Python Programming | 5 | Excellent hands-on labs |
| 2 | Priya Sharma | Python Programming | 4 | Good pace |
| 3 | Rohan Verma | Data Structures | 3 | Needs more examples |
| 4 | Sneha Iyer | Data Structures | 1 | Too fast |
| 5 | Karthik Rao | Database Systems | 5 | Great projects |
| 6 | Ananya Nair | Database Systems | 4 | *(blank)* |

Expected results after these 6 records:
- Total feedback = **6**
- Overall average = (5+4+3+1+5+4) / 6 = 22 / 6 = **3.67 / 5**
- Unique courses = **3**
- Course averages: Python Programming **4.50**, Database Systems **4.50**, Data Structures **2.00**
- Highest-rated course: **tie** between *Database Systems* and *Python Programming* at **4.50 / 5**

### Test cases

| # | Scenario | Steps / Input | Expected Result |
|---|---|---|---|
| 1 | Submit valid feedback | Name `Aarav Kumar`, Course `Python Programming`, Rating 5, comment | Green message "Thank you! Feedback #1 for Python Programming was saved successfully." Form clears. |
| 2 | Empty student name | Leave name blank, Course `Python Programming`, Rating 4 | Red error "Student name cannot be empty." Nothing saved. |
| 3 | Empty course name | Name `Test User`, leave course blank, Rating 4 | Red error "Course name cannot be empty." Nothing saved. |
| 3b | No rating selected | Fill name and course, choose no rating | Red error "Rating must be a whole number between 1 and 5." |
| 4 | Ratings 1 and 5 | Submit record 4 (rating 1) and record 5 (rating 5) | Both are saved. They show as `1 / 5 ★☆☆☆☆` and `5 / 5 ★★★★★` in View Feedback. |
| 5 | View all feedback | Open **View Feedback** with "All Courses" and empty search | 6 rows, newest first (ID 6 at the top), with columns Feedback ID, Student Name, Course Name, Rating, Stars, Comments. |
| 6 | Search by name | Type `priya` in the search box | 1 row: Priya Sharma (search ignores upper/lower case and matches part of a name). Searching `xyz` shows "No feedback matches…". |
| 7 | Filter by course | Select `Data Structures` | 2 rows: Sneha Iyer (1) and Rohan Verma (3). |
| 8 | Overall average | Open **Dashboard** or **Analytics** | Metric shows **3.67 / 5**. |
| 9 | Highest-rated course | Open **Analytics** | "2 courses are tied with an average of 4.50 / 5: Database Systems, Python Programming". The Dashboard card shows "2-way tie", with the names underneath. Then add `Meera`, `Python Programming`, 5: Python Programming becomes the only top course at **4.67**. |
| 10 | Course-wise summary | Open **Analytics** | Table: Database Systems 2 / 4.50 / 4★=1, 5★=1; Python Programming 2 / 4.50 / 4★=1, 5★=1; Data Structures 2 / 2.00 / 1★=1, 3★=1. Bar charts match the table. |
| 11 | Data persists | Stop the app (Ctrl+C), run `streamlit run app.py` again | All records, and the statistics, are still there. |
| 12 | Empty database | Stop the app, delete `feedback.db`, start again | Metrics show 0 / N/A, Dashboard and Analytics show "No feedback has been submitted yet…", View Feedback shows "No feedback records found…". No errors. |

### Extra checks
- **SQL injection:** searching for `' OR 1=1 --` returns no rows and causes no error, because the text is passed as a parameter.
- **Case-insensitive courses:** submitting course `python programming` saves it under the existing `Python Programming`.
- **Extra spaces:** `"  Data   Structures "` is saved as `Data Structures`.

---

## 7. Technologies

- Python 3.10+
- Streamlit (UI, metric cards, tables, Altair charts)
- SQLite through Python's built-in `sqlite3` module
- pandas (to prepare tables for display) and Altair (charts; installed with Streamlit)
