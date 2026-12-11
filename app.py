"""
app.py
------
Streamlit user interface for the Student Feedback Management System.

Pages (chosen from the sidebar):
    1. Dashboard       - key statistics, recent feedback, course rating overview
    2. Submit Feedback - form to add new feedback
    3. View Feedback   - table of all feedback with course filter and name search
    4. Analytics       - average rating, highest-rated course, course-wise summary

Run with:  streamlit run app.py
"""

import altair as alt
import pandas as pd
import streamlit as st

import database as db

# ---------------------------------------------------------------------------
# Page setup and styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Student Feedback Management System",
    page_icon="🎓",
    layout="wide",
)

NAVY = "#0B2545"
BLUE = "#1E40AF"
LIGHT_BLUE = "#DBEAFE"
STAR_COLORS = ["#BFDBFE", "#93C5FD", "#60A5FA", "#2563EB", "#1E3A8A"]  # 1★ .. 5★

PAGES = ["Dashboard", "Submit Feedback", "View Feedback", "Analytics"]
PAGE_ICONS = {
    "Dashboard": "📊",
    "Submit Feedback": "📝",
    "View Feedback": "📋",
    "Analytics": "📈",
}

CUSTOM_CSS = f"""
<style>
    .stApp {{ background-color: #F5F8FC; }}

    /* Sidebar */
    section[data-testid="stSidebar"] {{ background-color: {NAVY}; }}
    section[data-testid="stSidebar"] * {{ color: #FFFFFF !important; }}

    /* Header banner */
    .app-header {{
        background: linear-gradient(90deg, {NAVY} 0%, {BLUE} 100%);
        padding: 1.6rem 2rem;
        border-radius: 14px;
        margin-bottom: 1.5rem;
    }}
    .app-header h1 {{ color: #FFFFFF; font-size: 2rem; margin: 0; padding: 0; }}
    .app-header p  {{ color: {LIGHT_BLUE}; margin: 0.4rem 0 0 0; font-size: 1rem; }}

    /* Metric cards */
    div[data-testid="stMetric"] {{
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-left: 5px solid {BLUE};
        border-radius: 12px;
        padding: 1rem 1.2rem;
        box-shadow: 0 1px 3px rgba(11, 37, 69, 0.08);
    }}
    div[data-testid="stMetricLabel"] p {{ color: #475569; font-weight: 600; }}
    div[data-testid="stMetricValue"]   {{ color: {NAVY}; }}

    /* Section headings */
    h2, h3 {{ color: {NAVY} !important; }}

    /* Buttons */
    .stButton > button, .stFormSubmitButton > button {{
        background-color: {BLUE};
        color: #FFFFFF;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1.4rem;
        font-weight: 600;
    }}
    .stButton > button:hover, .stFormSubmitButton > button:hover {{
        background-color: {NAVY};
        color: #FFFFFF;
    }}
</style>
"""


# ---------------------------------------------------------------------------
# Small reusable helpers
# ---------------------------------------------------------------------------
def stars(rating):
    """Turn a number into a star string: 4 -> '★★★★☆'."""
    rating = int(rating)
    return "★" * rating + "☆" * (db.MAX_RATING - rating)


def render_header():
    st.markdown(
        """
        <div class="app-header">
            <h1>🎓 Student Feedback Management System</h1>
            <p>Collect course feedback from students and turn it into clear,
            data-driven insights on course quality.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_feedback_table(records):
    """Show feedback records in a clean table with clear column headings."""
    df = pd.DataFrame(records)
    df = df.rename(
        columns={
            "feedback_id": "Feedback ID",
            "student_name": "Student Name",
            "course_name": "Course Name",
            "rating": "Rating",
            "comments": "Comments",
        }
    )
    df["Stars"] = df["Rating"].apply(stars)
    df = df[["Feedback ID", "Student Name", "Course Name", "Rating", "Stars", "Comments"]]

    st.dataframe(
        df,
        hide_index=True,
        width="stretch",
        column_config={
            "Feedback ID": st.column_config.NumberColumn(width="small"),
            "Rating": st.column_config.NumberColumn(format="%d / 5"),
            "Stars": st.column_config.TextColumn(width="medium"),
            "Comments": st.column_config.TextColumn(width="large"),
        },
    )


def format_highest_rated(courses, average):
    """Return (display_text, caption) for the highest-rated course metric."""
    if not courses:
        return "N/A", "No feedback yet"
    if len(courses) == 1:
        return courses[0], f"{courses[0]} · Average {average:.2f} / 5"
    return f"{len(courses)}-way tie", f"{', '.join(courses)} · Average {average:.2f} / 5"


def average_rating_chart(summary):
    """Horizontal bar chart of average rating per course (scale fixed to 0-5)."""
    df = pd.DataFrame(summary)
    chart = (
        alt.Chart(df)
        .mark_bar(color=BLUE, cornerRadiusEnd=4)
        .encode(
            x=alt.X(
                "average_rating:Q",
                title="Average rating (out of 5)",
                scale=alt.Scale(domain=[0, 5]),
            ),
            y=alt.Y("course_name:N", title=None, sort="-x", axis=alt.Axis(labelLimit=220)),
            tooltip=[
                alt.Tooltip("course_name:N", title="Course"),
                alt.Tooltip("average_rating:Q", title="Average", format=".2f"),
                alt.Tooltip("total_feedback:Q", title="Submissions"),
            ],
        )
    )
    labels = chart.mark_text(align="left", dx=4, color=NAVY).encode(
        text=alt.Text("average_rating:Q", format=".2f")
    )
    height = max(160, 45 * len(df))
    return (chart + labels).properties(height=height)


def rating_distribution_chart(summary):
    """Stacked bar chart showing how many 1★..5★ ratings each course received."""
    df = pd.DataFrame(summary)
    star_columns = [f"stars_{n}" for n in range(1, 6)]
    long_df = df.melt(
        id_vars="course_name",
        value_vars=star_columns,
        var_name="rating",
        value_name="count",
    )
    long_df["rating"] = long_df["rating"].str.replace("stars_", "") + "★"
    long_df = long_df[long_df["count"] > 0]

    chart = (
        alt.Chart(long_df)
        .mark_bar()
        .encode(
            x=alt.X("count:Q", title="Number of ratings", axis=alt.Axis(tickMinStep=1)),
            y=alt.Y("course_name:N", title=None, axis=alt.Axis(labelLimit=220)),
            color=alt.Color(
                "rating:N",
                title="Rating",
                scale=alt.Scale(
                    domain=["1★", "2★", "3★", "4★", "5★"], range=STAR_COLORS
                ),
            ),
            order=alt.Order("rating:N"),
            tooltip=[
                alt.Tooltip("course_name:N", title="Course"),
                alt.Tooltip("rating:N", title="Rating"),
                alt.Tooltip("count:Q", title="Count"),
            ],
        )
    )
    return chart.properties(height=max(160, 45 * len(df)))


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def show_dashboard():
    total = db.get_total_feedback_count()
    average = db.get_average_rating()
    courses = db.get_courses()
    best_courses, best_average = db.get_highest_rated_courses()
    best_text, best_caption = format_highest_rated(best_courses, best_average)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Feedback", total)
    col2.metric(
        "Overall Average Rating",
        f"{average:.2f} / 5" if average is not None else "N/A",
    )
    col3.metric("Unique Courses", len(courses))
    col4.metric("Highest-Rated Course", best_text, help=best_caption)
    col4.caption(best_caption)

    if total == 0:
        st.info(
            "No feedback has been submitted yet. "
            "Go to **Submit Feedback** in the sidebar to add the first entry."
        )
        return

    st.write("")
    left, right = st.columns([3, 2], gap="large")

    with left:
        st.subheader("🕒 Recent Feedback")
        render_feedback_table(db.get_feedback(limit=5))

    with right:
        st.subheader("📊 Course Rating Overview")
        st.altair_chart(average_rating_chart(db.get_course_summary()), width="stretch")


def show_submit_feedback():
    st.subheader("📝 Submit Course Feedback")
    st.write("Fill in the form below. Fields marked with * are required.")

    existing_courses = db.get_courses()

    with st.form("feedback_form", clear_on_submit=True):
        student_name = st.text_input("Student Name *", placeholder="e.g. Priya Sharma")
        course_name = st.text_input("Course Name *", placeholder="e.g. Python Programming")
        if existing_courses:
            st.caption("Existing courses: " + ", ".join(existing_courses))

        rating = st.radio(
            "Rating *",
            options=[1, 2, 3, 4, 5],
            index=None,
            horizontal=True,
            format_func=lambda r: f"{stars(r)}  ({r})",
        )
        comments = st.text_area(
            "Comments",
            placeholder="What did you like? What could be improved?",
            max_chars=db.MAX_COMMENT_LENGTH,
            height=130,
        )
        submitted = st.form_submit_button("Submit Feedback")

    if submitted:
        errors = db.validate_feedback(student_name, course_name, rating, comments)
        if errors:
            for message in errors:
                st.error(message)
            return

        feedback_id = db.insert_feedback(student_name, course_name, rating, comments)
        st.success(
            f"Thank you! Feedback #{feedback_id} for "
            f"**{db.clean_text(course_name)}** was saved successfully."
        )


def show_view_feedback():
    st.subheader("📋 Feedback Records")

    total = db.get_total_feedback_count()
    if total == 0:
        st.info("No feedback records found. Submit some feedback to see it here.")
        return

    col1, col2 = st.columns(2)
    with col1:
        course_options = ["All Courses"] + db.get_courses()
        selected_course = st.selectbox("Filter by course", course_options)
    with col2:
        name_search = st.text_input(
            "Search by student name", placeholder="Type part of a name..."
        )

    course_filter = None if selected_course == "All Courses" else selected_course
    records = db.get_feedback(course_filter=course_filter, name_search=name_search)

    if not records:
        st.warning("No feedback matches the selected filter or search.")
        return

    st.caption(f"Showing {len(records)} of {total} record(s), newest first.")
    render_feedback_table(records)


def show_analytics():
    st.subheader("📈 Feedback Analytics")

    total = db.get_total_feedback_count()
    average = db.get_average_rating()
    best_courses, best_average = db.get_highest_rated_courses()

    if total == 0:
        col1, col2 = st.columns(2)
        col1.metric("Overall Average Rating", "N/A")
        col2.metric("Highest-Rated Course", "N/A")
        st.info("No feedback has been submitted yet, so there is nothing to analyse.")
        return

    # Feature 3: overall average rating
    col1, col2, col3 = st.columns(3)
    col1.metric("Overall Average Rating", f"{average:.2f} / 5", help=f"Based on {total} submission(s)")
    col2.metric("Total Submissions", total)
    col3.metric("Courses Reviewed", len(db.get_courses()))

    # Feature 4: highest-rated course (all ties shown)
    st.write("")
    st.markdown("#### 🏆 Highest-Rated Course")
    if len(best_courses) == 1:
        st.success(f"**{best_courses[0]}** with an average rating of **{best_average:.2f} / 5**")
    else:
        tied = ", ".join(f"**{name}**" for name in best_courses)
        st.success(
            f"{len(best_courses)} courses are tied with an average of "
            f"**{best_average:.2f} / 5**: {tied}"
        )

    # Feature 5: course-wise rating summary
    summary = db.get_course_summary()
    st.markdown("#### 📚 Course-wise Rating Summary")
    summary_df = pd.DataFrame(summary).rename(
        columns={
            "course_name": "Course Name",
            "total_feedback": "Total Feedback",
            "average_rating": "Average Rating",
            "stars_1": "1★",
            "stars_2": "2★",
            "stars_3": "3★",
            "stars_4": "4★",
            "stars_5": "5★",
        }
    )
    st.dataframe(
        summary_df,
        hide_index=True,
        width="stretch",
        column_config={
            "Average Rating": st.column_config.ProgressColumn(
                "Average Rating", format="%.2f", min_value=0, max_value=5
            ),
        },
    )

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### Average Rating by Course")
        st.altair_chart(average_rating_chart(summary), width="stretch")
    with right:
        st.markdown("#### Rating Distribution by Course")
        st.altair_chart(rating_distribution_chart(summary), width="stretch")

    st.markdown("#### Overall Rating Distribution")
    distribution = db.get_rating_distribution()
    dist_df = pd.DataFrame(
        {"Rating": [f"{r}★" for r in distribution], "Count": list(distribution.values())}
    )
    st.bar_chart(dist_df, x="Rating", y="Count", color=BLUE, height=260)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def render_sidebar():
    with st.sidebar:
        st.markdown("## 🎓 Feedback System")
        st.markdown("---")
        page = st.radio(
            "Navigation",
            PAGES,
            format_func=lambda name: f"{PAGE_ICONS[name]}  {name}",
        )
        st.markdown("---")
        st.caption("Built with Python · Streamlit · SQLite")
    return page


def main():
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    page = render_sidebar()
    render_header()

    page_functions = {
        "Dashboard": show_dashboard,
        "Submit Feedback": show_submit_feedback,
        "View Feedback": show_view_feedback,
        "Analytics": show_analytics,
    }

    try:
        db.init_db()  # creates feedback.db and the table if missing
        page_functions[page]()
    except db.DatabaseError as error:
        st.error(f"⚠️ {error}")
        st.info("Check that feedback.db is not open in another program and try again.")


if __name__ == "__main__":
    main()
