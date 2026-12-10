
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import sqlite3

st.set_page_config(page_title="Student Performance Dashboard", layout="wide")
st.title("Student Performance Dashboard")

# Connect to Database
conn = sqlite3.connect("student_performance.db", check_same_thread=False)
cursor = conn.cursor()

# Create Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    gender TEXT, age INTEGER, hours_studied REAL,
    exam_score REAL, attendance REAL,
    parental_involvement TEXT,
    access_to_resources TEXT, motivation_level TEXT
)
""")
conn.commit()

# Insert CSV Data Only Once
cursor.execute("SELECT COUNT(*) FROM students")

if cursor.fetchone()[0] == 0:
    df = pd.read_csv("StudentPerformanceFactors - StudentPerformanceFactors.csv")
    df = df.fillna(df.median(numeric_only=True))

    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].fillna(df[col].mode()[0])

    for _, row in df.iterrows():
        age = row["Age"] if "Age" in df.columns else None

        cursor.execute("""
        INSERT INTO students
        (gender, age, hours_studied, exam_score, attendance,
         parental_involvement, access_to_resources, motivation_level)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (row["Gender"], age, row["Hours_Studied"],
              row["Exam_Score"], row["Attendance"],
              row["Parental_Involvement"],
              row["Access_to_Resources"], row["Motivation_Level"]))

    conn.commit()

# Read Database Records
data = pd.read_sql_query("SELECT * FROM students", conn)

# Dashboard Filters
st.sidebar.header("Filters")

gender = st.sidebar.multiselect("Gender", data["gender"].unique(),
                                default=list(data["gender"].unique()))
parent = st.sidebar.multiselect("Parental Involvement", data["parental_involvement"].unique(),
                                default=list(data["parental_involvement"].unique()))
resources = st.sidebar.multiselect("Access to Resources", data["access_to_resources"].unique(),
                                   default=list(data["access_to_resources"].unique()))
motivation = st.sidebar.multiselect("Motivation Level", data["motivation_level"].unique(),
                                    default=list(data["motivation_level"].unique()))

filtered = data[
    (data["gender"].isin(gender)) &
    (data["parental_involvement"].isin(parent)) &
    (data["access_to_resources"].isin(resources)) &
    (data["motivation_level"].isin(motivation))
]

# Dashboard
st.header("Student Statistics")

if not filtered.empty:
    c1, c2, c3 = st.columns(3)
    c1.metric("Average Exam Score", round(filtered["exam_score"].mean(), 2))
    c2.metric("Average Attendance", round(filtered["attendance"].mean(), 2))
    c3.metric("Average Study Hours", round(filtered["hours_studied"].mean(), 2))

    # Bar Chart
    st.subheader("Average Exam Score by Gender")
    fig, ax = plt.subplots()
    filtered.groupby("gender")["exam_score"].mean().plot(kind="bar", ax=ax)
    st.pyplot(fig)
    plt.close(fig)

    # Pie Chart
    st.subheader("Performance Categories")
    categories = pd.cut(filtered["exam_score"],
                        bins=[-float("inf"), 60, 80, float("inf")],
                        labels=["Needs Improvement", "Good", "Excellent"])
    fig, ax = plt.subplots(figsize=(7, 5))
    counts = categories.value_counts()
    wedges, _, _ = ax.pie(counts, autopct="%1.1f%%", startangle=90)
    ax.legend(wedges, counts.index, loc="center left", bbox_to_anchor=(1, 0.5))
    ax.axis("equal")
    st.pyplot(fig)
    plt.close(fig)

    # Histogram
    st.subheader("Distribution of Exam Scores")
    fig, ax = plt.subplots()
    ax.hist(filtered["exam_score"], bins=15, edgecolor="black")
    st.pyplot(fig)
    plt.close(fig)

    # Scatter Plot
    st.subheader("Study Hours vs Exam Scores")
    fig, ax = plt.subplots()
    ax.scatter(filtered["hours_studied"], filtered["exam_score"])
    ax.set_xlabel("Hours Studied")
    ax.set_ylabel("Exam Score")
    st.pyplot(fig)
    plt.close(fig)

    # Comparative Table
    st.subheader("Average Score by Parental Involvement")
    summary = filtered.groupby("parental_involvement")["exam_score"].mean().reset_index()
    st.dataframe(summary)

    # Download CSV
    st.download_button("Download CSV", filtered.to_csv(index=False),
                       "filtered_data.csv", "text/csv")
else:
    st.warning("No students found. Change the filters.")

# CRUD Operations
st.header("Student Database Management")

# CREATE
st.subheader("1. Add Student")

with st.form("add"):
    g = st.selectbox("Gender", ["Male", "Female"])
    a = st.number_input("Age", 1, 100, 18)
    h = st.number_input("Hours Studied", 0.0, 24.0)
    s = st.number_input("Exam Score", 0.0, 100.0)
    at = st.number_input("Attendance", 0.0, 100.0)
    p = st.selectbox("Parental Involvement", ["Low", "Medium", "High"])
    r = st.selectbox("Access to Resources", ["Low", "Medium", "High"])
    m = st.selectbox("Motivation Level", ["Low", "Medium", "High"])

    if st.form_submit_button("Add Student"):
        cursor.execute("""
        INSERT INTO students
        (gender, age, hours_studied, exam_score, attendance,
         parental_involvement, access_to_resources, motivation_level)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (g, a, h, s, at, p, r, m))
        conn.commit()
        st.success("Student Added!")
        st.rerun()

# READ
st.subheader("2. All Student Records")
st.dataframe(pd.read_sql_query("SELECT * FROM students", conn))

# UPDATE
st.subheader("3. Update Student")

with st.form("update"):
    uid = st.number_input("Student ID to Update", min_value=1, step=1)
    ug = st.selectbox("New Gender", ["Male", "Female"])
    ua = st.number_input("New Age", 1, 100, 18)
    uh = st.number_input("New Study Hours", 0.0, 24.0)
    us = st.number_input("New Exam Score", 0.0, 100.0)
    uat = st.number_input("New Attendance", 0.0, 100.0)

    if st.form_submit_button("Update Student"):
        cursor.execute("""
        UPDATE students SET gender=?, age=?, hours_studied=?,
        exam_score=?, attendance=? WHERE student_id=?
        """, (ug, ua, uh, us, uat, uid))
        conn.commit()
        if cursor.rowcount:
            st.success("Student Updated!")
        else:
            st.warning("Student ID not found.")
        st.rerun()

# DELETE
st.subheader("4. Delete Student")

with st.form("delete"):
    did = st.number_input("Student ID to Delete", min_value=1, step=1)
    if st.form_submit_button("Delete Student"):
        cursor.execute("DELETE FROM students WHERE student_id=?", (did,))
        conn.commit()
        if cursor.rowcount:
            st.success("Student Deleted!")
        else:
            st.warning("Student ID not found.")
        st.rerun()

# SEARCH
st.subheader("5. Search Student")

with st.form("search"):
    sid = st.number_input("Enter Student ID", min_value=1, step=1)
    if st.form_submit_button("Search"):
        result = pd.read_sql_query(
            "SELECT * FROM students WHERE student_id=?",
            conn, params=(sid,)
        )
        if not result.empty:
            st.dataframe(result)
        else:
            st.warning("Student ID not found.")

# Updated Records
st.subheader("Updated Student Records")
st.dataframe(pd.read_sql_query("SELECT * FROM students", conn))

conn.close()
