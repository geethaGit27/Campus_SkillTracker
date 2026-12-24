
import streamlit as st
import pandas as pd
from database import get_connection, get_user_department_ids


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Campus SkillTrack Dashboard",
    page_icon="📊",
    layout="wide"
)
from ui import apply_theme, show_branding

apply_theme()
show_branding()
st.title("📊 Campus SkillTrack Dashboard")
st.caption("Campus-wide skill development and assessment monitoring")


# =====================================================
# LOGIN AND ROLE ACCESS
# =====================================================

user = st.session_state.get("user")

if user is None:
    st.warning("Please log in to access the dashboard.")
    st.stop()

user_id = user["id"]
role = user["role"]

if role not in ["Admin", "Staff", "Management"]:
    st.error("You do not have permission to access this dashboard.")
    st.stop()


# =====================================================
# LOAD DATABASE DATA
# =====================================================

@st.cache_data(ttl=30)
def load_dashboard_data():

    with get_connection() as conn:

        departments = pd.read_sql_query(
            """
            SELECT *
            FROM departments
            WHERE is_active = 1
            ORDER BY department_name
            """,
            conn
        )

        students = pd.read_sql_query(
            """
            SELECT
                s.*,
                d.department_name
            FROM students s
            JOIN departments d
                ON s.department_id = d.id
            WHERE s.is_active = 1
            """,
            conn
        )

        skills = pd.read_sql_query(
            """
            SELECT
                sk.*,
                d.department_name,
                u.full_name AS mentor_name
            FROM skills sk
            JOIN departments d
                ON sk.department_id = d.id
            LEFT JOIN users u
                ON sk.mentor_id = u.id
            WHERE sk.is_active = 1
            """,
            conn
        )

        assessments = pd.read_sql_query(
            """
            SELECT
                a.*,
                sk.skill_name,
                sk.department_id,
                d.department_name
            FROM assessments a
            JOIN skills sk
                ON a.skill_id = sk.id
            JOIN departments d
                ON sk.department_id = d.id
            """,
            conn
        )

        results = pd.read_sql_query(
            """
            SELECT
                ar.*,
                a.skill_id,
                a.title AS assessment_title,
                sk.department_id,
                sk.skill_name
            FROM assessment_results ar
            JOIN assessments a
                ON ar.assessment_id = a.id
            JOIN skills sk
                ON a.skill_id = sk.id
            """,
            conn
        )

    return departments, students, skills, assessments, results


try:

    (
        departments,
        students,
        skills,
        assessments,
        results
    ) = load_dashboard_data()

except Exception as e:

    st.error(f"Unable to load dashboard data: {e}")
    st.stop()


# =====================================================
# ROLE-BASED DEPARTMENT FILTER
# =====================================================

if role == "Staff":

    assigned_ids = get_user_department_ids(user_id)

    departments = departments[
        departments["id"].isin(assigned_ids)
    ]

    students = students[
        students["department_id"].isin(assigned_ids)
    ]

    skills = skills[
        skills["department_id"].isin(assigned_ids)
    ]

    assessments = assessments[
        assessments["department_id"].isin(assigned_ids)
    ]

    results = results[
        results["department_id"].isin(assigned_ids)
    ]


if departments.empty:

    st.warning("No departments are available for your account.")
    st.stop()


# =====================================================
# FILTERS
# =====================================================

st.subheader("Dashboard Filters")

col1, col2 = st.columns(2)

department_names = ["All Departments"] + sorted(
    departments["department_name"].dropna().unique().tolist()
)

with col1:

    selected_department = st.selectbox(
        "Department",
        department_names
    )

with col2:

    batch_names = ["All Batches"] + sorted(
        students["batch"].dropna().astype(str).unique().tolist()
    )

    selected_batch = st.selectbox(
        "Student Batch",
        batch_names
    )


# =====================================================
# APPLY FILTERS
# =====================================================

filtered_students = students.copy()
filtered_skills = skills.copy()
filtered_assessments = assessments.copy()
filtered_results = results.copy()

if selected_department != "All Departments":

    filtered_students = filtered_students[
        filtered_students["department_name"] == selected_department
    ]

    filtered_skills = filtered_skills[
        filtered_skills["department_name"] == selected_department
    ]

    filtered_assessments = filtered_assessments[
        filtered_assessments["department_name"] == selected_department
    ]

    filtered_results = filtered_results[
        filtered_results["department_id"].isin(
            filtered_skills["department_id"]
        )
    ]


if selected_batch != "All Batches":

    filtered_students = filtered_students[
        filtered_students["batch"].astype(str) == selected_batch
    ]

    selected_student_ids = filtered_students["id"].tolist()

    filtered_results = filtered_results[
        filtered_results["student_id"].isin(selected_student_ids)
    ]


filtered_assessments = filtered_assessments[
    filtered_assessments["skill_id"].isin(
        filtered_skills["id"]
    )
]

filtered_results = filtered_results[
    filtered_results["skill_id"].isin(
        filtered_skills["id"]
    )
]


# =====================================================
# KEY PERFORMANCE INDICATORS
# =====================================================

total_departments = departments["id"].nunique()

total_students = filtered_students["id"].nunique()

total_skills = filtered_skills["id"].nunique()

total_assessments = filtered_assessments["id"].nunique()

completed = 0
pending = 0
absent = 0
not_started = 0
not_applicable = 0

if not filtered_results.empty:

    completed = int(
        (filtered_results["status"] == "Completed").sum()
    )

    pending = int(
        (filtered_results["status"] == "Pending").sum()
    )

    absent = int(
        (filtered_results["status"] == "Absent").sum()
    )

    not_started = int(
        (filtered_results["status"] == "Not Started").sum()
    )

    not_applicable = int(
        (filtered_results["status"] == "Not Applicable").sum()
    )


# Calculate applicable assessment-student combinations.
# Only assessments whose skills belong to the filtered
# departments are included.

if selected_batch == "All Batches":

    expected_submissions = (
        filtered_students["id"].nunique()
        * filtered_assessments["id"].nunique()
    )

else:

    expected_submissions = (
        filtered_students["id"].nunique()
        * filtered_assessments["id"].nunique()
    )

# Use the actual student-assessment combinations rather
# than assuming every student takes every assessment.
expected_submissions = 0

if not filtered_assessments.empty and not filtered_students.empty:

    student_counts = filtered_students.groupby(
        "department_id"
    )["id"].nunique()

    assessment_counts = filtered_assessments.groupby(
        "department_id"
    )["id"].nunique()

    for dept_id in student_counts.index:

        expected_submissions += (
            int(student_counts.get(dept_id, 0))
            * int(assessment_counts.get(dept_id, 0))
        )


recorded_completed = completed

completion_rate = (
    recorded_completed / expected_submissions * 100
    if expected_submissions > 0 else 0
)

valid_marks = []

if not filtered_results.empty:

    valid_marks = filtered_results.loc[
        (filtered_results["status"] == "Completed")
        & (filtered_results["total_marks"].notna()),
        "total_marks"
    ].astype(float).tolist()

average_score = (
    sum(valid_marks) / len(valid_marks)
    if valid_marks else 0
)


# =====================================================
# DISPLAY KPI CARDS
# =====================================================

st.divider()

st.subheader("Campus Performance Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Departments", total_departments)
c2.metric("Students", total_students)
c3.metric("Active Skills", total_skills)
c4.metric("Assessments", total_assessments)

c5, c6, c7, c8 = st.columns(4)

c5.metric("Completed", completed)
c6.metric("Pending", pending)
c7.metric("Average Score", f"{average_score:.2f}")
c8.metric("Completion Rate", f"{completion_rate:.1f}%")


# =====================================================
# STATUS SUMMARY
# =====================================================

st.divider()

st.subheader("Assessment Status Summary")

status_df = pd.DataFrame({
    "Status": [
        "Completed",
        "Pending",
        "Absent",
        "Not Started",
        "Not Applicable"
    ],
    "Students": [
        completed,
        pending,
        absent,
        not_started,
        not_applicable
    ]
})

left, right = st.columns(2)

with left:

    st.dataframe(
        status_df,
        use_container_width=True,
        hide_index=True
    )

with right:

    if status_df["Students"].sum() > 0:

        st.bar_chart(
            status_df.set_index("Status"),
            y="Students"
        )

    else:

        st.info("No assessment results available yet.")


# =====================================================
# DEPARTMENT-WISE PERFORMANCE
# =====================================================

st.divider()

st.subheader("Department-wise Performance")

department_report = []

for _, dept in departments.iterrows():

    dept_id = dept["id"]

    dept_students = students[
        students["department_id"] == dept_id
    ]

    dept_skills = skills[
        skills["department_id"] == dept_id
    ]

    dept_assessments = assessments[
        assessments["department_id"] == dept_id
    ]

    dept_results = results[
        results["department_id"] == dept_id
    ]

    dept_completed = int(
        (dept_results["status"] == "Completed").sum()
    )

    dept_expected = (
        dept_students["id"].nunique()
        * dept_assessments["id"].nunique()
    )

    dept_rate = (
        dept_completed / dept_expected * 100
        if dept_expected > 0 else 0
    )

    department_report.append({
        "Department": dept["department_name"],
        "Students": dept_students["id"].nunique(),
        "Skills": dept_skills["id"].nunique(),
        "Assessments": dept_assessments["id"].nunique(),
        "Completed": dept_completed,
        "Completion Rate (%)": round(dept_rate, 2)
    })


department_df = pd.DataFrame(department_report)

st.dataframe(
    department_df,
    use_container_width=True,
    hide_index=True
)

if not department_df.empty:

    st.bar_chart(
        department_df.set_index("Department"),
        y="Completion Rate (%)"
    )


# =====================================================
# SKILL-WISE PERFORMANCE
# =====================================================

st.divider()

st.subheader("Skill-wise Performance")

skill_report = []

for _, skill in filtered_skills.iterrows():

    skill_results = filtered_results[
        filtered_results["skill_id"] == skill["id"]
    ]

    skill_marks = skill_results.loc[
        (skill_results["status"] == "Completed")
        & (skill_results["total_marks"].notna()),
        "total_marks"
    ].astype(float)

    skill_report.append({

        "Department": skill["department_name"],

        "Skill": skill["skill_name"],

        "Mentor": skill.get("mentor_name", "") or "Not Assigned",

        "Assessments": filtered_assessments[
            filtered_assessments["skill_id"] == skill["id"]
        ]["id"].nunique(),

        "Completed Records": int(
            (skill_results["status"] == "Completed").sum()
        ),

        "Average Marks": round(
            skill_marks.mean(), 2
        ) if not skill_marks.empty else 0
    })


skill_df = pd.DataFrame(skill_report)

if not skill_df.empty:

    st.dataframe(
        skill_df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No skills available for the selected filters.")


# =====================================================
# BATCH-WISE PERFORMANCE
# =====================================================

st.divider()

st.subheader("Batch-wise Student Strength")

if not filtered_students.empty:

    batch_df = (
        filtered_students
        .groupby("batch")
        .size()
        .reset_index(name="Total Students")
    )

    batch_df.columns = ["Batch", "Total Students"]

    st.bar_chart(
        batch_df.set_index("Batch")
    )

    st.dataframe(
        batch_df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No student records available.")


# =====================================================
# ASSESSMENT REPORT
# =====================================================

st.divider()

st.subheader("Assessment Report")

if not filtered_assessments.empty:

    assessment_report = []

    for _, assessment in filtered_assessments.iterrows():

        assessment_results = filtered_results[
            filtered_results["assessment_id"] == assessment["id"]
        ]

        assessment_report.append({

            "Department": assessment["department_name"],

            "Skill": assessment["skill_name"],

            "Assessment": assessment["title"],

            "Week": assessment["week_number"],

            "Maximum Marks": assessment["max_marks"],

            "Completed": int(
                (assessment_results["status"] == "Completed").sum()
            ),

            "Pending": int(
                (assessment_results["status"] == "Pending").sum()
            ),

            "Absent": int(
                (assessment_results["status"] == "Absent").sum()
            )
        })

    assessment_df = pd.DataFrame(assessment_report)

    st.dataframe(
        assessment_df,
        use_container_width=True,
        hide_index=True
    )

else:

    st.info("No assessments have been created yet.")


# =====================================================
# EXPORT DASHBOARD REPORTS
# =====================================================

st.divider()

st.subheader("Download Dashboard Reports")

from io import BytesIO

excel_buffer = BytesIO()

with pd.ExcelWriter(
    excel_buffer,
    engine="openpyxl"
) as writer:

    department_df.to_excel(
        writer,
        sheet_name="Department Report",
        index=False
    )

    skill_df.to_excel(
        writer,
        sheet_name="Skill Report",
        index=False
    )

    status_df.to_excel(
        writer,
        sheet_name="Status Summary",
        index=False
    )

    if not filtered_students.empty:

        filtered_students[
            [
                "register_number",
                "student_name",
                "department_name",
                "batch"
            ]
        ].to_excel(
            writer,
            sheet_name="Student List",
            index=False
        )

    if not filtered_assessments.empty:

        assessment_df.to_excel(
            writer,
            sheet_name="Assessment Report",
            index=False
        )


excel_buffer.seek(0)

st.download_button(
    label="📥 Download Complete Dashboard Report",
    data=excel_buffer,
    file_name="Campus_SkillTrack_Dashboard.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    use_container_width=True
)


# =====================================================
# REFRESH DASHBOARD
# =====================================================

if st.button("🔄 Refresh Dashboard"):

    load_dashboard_data.clear()
    st.rerun()

st.caption(
    "Campus SkillTrack | Dashboard data refreshes automatically "
    "when the page is reloaded or the refresh button is clicked."
)
