
import streamlit as st
import pandas as pd

from datetime import date

from database import (
    get_all_departments,
    get_user_department_ids,
    get_all_skills,
    get_students,
    create_assessment,
    get_assessments_for_skill,
    get_assessment_results,
    save_assessment_results
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Marks Entry",
    page_icon="📝",
    layout="wide"
)

st.title("📝 Assessment & Marks Entry")
st.caption("Create assessments, enter student marks, edit and track submissions.")


# =========================================================
# LOGIN AND ACCESS CONTROL
# =========================================================

user = st.session_state.get("user")

if user is None:
    st.warning("Please log in to access this page.")
    st.stop()

user_id = user["id"]
user_role = user["role"]

if user_role not in ["Admin", "Staff"]:
    st.error("You do not have permission to enter marks.")
    st.stop()


# =========================================================
# LOAD DEPARTMENTS
# =========================================================

departments = get_all_departments()

departments = [
    dict(d) for d in departments
    if d["is_active"] == 1
]

if user_role == "Staff":
    assigned_ids = get_user_department_ids(user_id)

    departments = [
        d for d in departments
        if d["id"] in assigned_ids
    ]

if not departments:
    st.warning("No departments are assigned to your account.")
    st.stop()


department_options = {
    d["department_name"]: d["id"]
    for d in departments
}

selected_department = st.selectbox(
    "Select Department",
    list(department_options.keys())
)

department_id = department_options[selected_department]


# =========================================================
# LOAD SKILLS
# =========================================================

all_skills = get_all_skills()

skills = [
    dict(s) for s in all_skills
    if s["department_id"] == department_id
    and s["is_active"] == 1
]

if not skills:
    st.warning("No active skills found for this department.")
    st.stop()


skill_options = {
    s["skill_name"]: s["id"]
    for s in skills
}

selected_skill = st.selectbox(
    "Select Skill / Subject",
    list(skill_options.keys())
)

skill_id = skill_options[selected_skill]


# =========================================================
# CREATE NEW ASSESSMENT
# =========================================================

st.divider()

with st.expander("➕ Create New Assessment / Task", expanded=False):

    with st.form("create_assessment_form"):

        assessment_title = st.text_input(
            "Assessment / Task Name",
            placeholder="Example: Week 1 - Java Programming"
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            week_number = st.number_input(
                "Week Number",
                min_value=1,
                max_value=52,
                value=1,
                step=1
            )

        with col2:
            assessment_date = st.date_input(
                "Assessment Date",
                value=date.today()
            )

        with col3:
            max_marks = st.number_input(
                "Maximum Marks",
                min_value=1.0,
                value=100.0,
                step=1.0
            )

        create_button = st.form_submit_button(
            "Create Assessment",
            use_container_width=True
        )

        if create_button:

            if not assessment_title.strip():
                st.error("Please enter an assessment name.")

            else:
                create_assessment(
                    skill_id=skill_id,
                    title=assessment_title,
                    week_number=int(week_number),
                    assessment_date=assessment_date.isoformat(),
                    max_marks=float(max_marks),
                    created_by=user_id
                )

                st.success("Assessment created successfully.")
                st.rerun()


# =========================================================
# SELECT EXISTING ASSESSMENT
# =========================================================

st.divider()

st.subheader("Assessment Marks Entry")

assessments = get_assessments_for_skill(skill_id)

assessments = [dict(a) for a in assessments]

if not assessments:
    st.info("No assessments available. Create an assessment first.")
    st.stop()


assessment_options = {
    f'{a["title"]} | Week {a["week_number"]}': a["id"]
    for a in assessments
}

selected_assessment_label = st.selectbox(
    "Select Assessment",
    list(assessment_options.keys())
)

assessment_id = assessment_options[selected_assessment_label]

selected_assessment = next(
    a for a in assessments
    if a["id"] == assessment_id
)

maximum_marks = float(selected_assessment["max_marks"])


# =========================================================
# SELECT STUDENT BATCH
# =========================================================

students_all = get_students(department_id=department_id)

students_all = [dict(s) for s in students_all]

if not students_all:
    st.warning("No students found in this department.")
    st.stop()


available_batches = sorted(
    set(
        s["batch"]
        for s in students_all
        if s["batch"]
    )
)

if not available_batches:
    st.warning("No student batches found.")
    st.stop()


selected_batch = st.selectbox(
    "Select Student Batch",
    available_batches
)

students = [
    s for s in students_all
    if s["batch"] == selected_batch
]

if not students:
    st.warning("No students found in the selected batch.")
    st.stop()


# =========================================================
# LOAD EXISTING RESULTS
# =========================================================

existing_results = get_assessment_results(assessment_id)

# Supported database status values.
STATUS_OPTIONS = [
    "Completed",
    "Pending",
    "Absent",
    "Not Started",
    "Not Applicable"
]


# =========================================================
# PREPARE STUDENT DATA FOR EDITING
# =========================================================

table_data = []

for student in students:

    student_id = student["id"]

    existing = existing_results.get(student_id, {})

    status = existing.get("status", "Pending")

    if status not in STATUS_OPTIONS:
        status = "Pending"

    table_data.append({
        "Student ID": student_id,
        "Register Number": student["register_number"],
        "Student Name": student["student_name"],
        "Status": status,
        "Marks": existing.get("total_marks"),
        "Remarks": existing.get("remarks") or ""
    })


df = pd.DataFrame(table_data)


# =========================================================
# DISPLAY EDITABLE MARKS TABLE
# =========================================================

st.write(f"**Assessment:** {selected_assessment['title']}")
st.write(f"**Maximum Marks:** {maximum_marks}")
st.write(f"**Students in selected batch:** {len(students)}")

st.info(
    "Enter marks for Completed students. "
    "For other statuses, marks will be cleared when saved."
)

edited_df = st.data_editor(
    df,
    use_container_width=True,
    hide_index=True,
    num_rows="fixed",
    key=f"marks_editor_{assessment_id}_{selected_batch}",
    disabled=[
        "Student ID",
        "Register Number",
        "Student Name"
    ],
    column_config={
        "Status": st.column_config.SelectboxColumn(
            "Status",
            options=STATUS_OPTIONS,
            required=True
        ),
        "Marks": st.column_config.NumberColumn(
            "Marks",
            min_value=0.0,
            max_value=maximum_marks,
            step=0.5,
            format="%.2f"
        ),
        "Remarks": st.column_config.TextColumn(
            "Remarks",
            width="large"
        )
    }
)


# =========================================================
# SAVE / UPDATE MARKS
# =========================================================

if st.button(
    "💾 Save / Update Marks",
    type="primary",
    use_container_width=True
):

    records_to_save = []
    validation_errors = []

    for _, row in edited_df.iterrows():

        status = row["Status"]
        marks = row["Marks"]

        if status == "Completed":

            if pd.isna(marks):
                validation_errors.append(
                    f'{row["Register Number"]}: Marks are required.'
                )
                continue

            if float(marks) < 0 or float(marks) > maximum_marks:
                validation_errors.append(
                    f'{row["Register Number"]}: Marks must be between 0 and {maximum_marks}.'
                )
                continue

            marks_value = float(marks)

        else:
            marks_value = None

        records_to_save.append({
            "student_id": int(row["Student ID"]),
            "status": status,
            "total_marks": marks_value,
            "remarks": str(row["Remarks"] or "")
        })

    if validation_errors:

        st.error("Please correct the following errors:")

        for error in validation_errors:
            st.write(f"- {error}")

    else:

        try:

            save_assessment_results(
                assessment_id=assessment_id,
                student_records=records_to_save,
                updated_by=user_id
            )

            st.success("Marks saved / updated successfully!")

            st.rerun()

        except Exception as e:

            st.error(f"Unable to save marks: {e}")


# =========================================================
# REFRESH RESULTS FOR SUMMARY
# =========================================================

results = get_assessment_results(assessment_id)

# Include only students belonging to the selected batch.
batch_student_ids = {
    s["id"] for s in students
}

batch_results = {
    student_id: result
    for student_id, result in results.items()
    if student_id in batch_student_ids
}


# =========================================================
# TASK SUBMISSION SUMMARY
# =========================================================

st.divider()

st.subheader("📊 Task Submission Summary")

total_students = len(students)

completed = sum(
    1 for r in batch_results.values()
    if r["status"] == "Completed"
)

pending = sum(
    1 for r in batch_results.values()
    if r["status"] == "Pending"
)

absent = sum(
    1 for r in batch_results.values()
    if r["status"] == "Absent"
)

not_started = sum(
    1 for r in batch_results.values()
    if r["status"] == "Not Started"
)

not_applicable = sum(
    1 for r in batch_results.values()
    if r["status"] == "Not Applicable"
)

# Students without a saved result are treated as Pending.
unrecorded = total_students - len(batch_results)

pending += unrecorded


# =========================================================
# SUMMARY METRICS
# =========================================================

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Students",
    total_students
)

col2.metric(
    "Completed",
    completed
)

col3.metric(
    "Pending",
    pending
)

col4, col5, col6 = st.columns(3)

col4.metric(
    "Absent",
    absent
)

col5.metric(
    "Not Started",
    not_started
)

col6.metric(
    "Not Applicable",
    not_applicable
)


# =========================================================
# AVERAGE SCORE
# =========================================================

valid_marks = [
    r["total_marks"]
    for r in batch_results.values()
    if r["status"] == "Completed"
    and r["total_marks"] is not None
]

average_score = (
    sum(float(m) for m in valid_marks) / len(valid_marks)
    if valid_marks else 0
)

# =========================================================
# SUBMISSION RATE
# =========================================================

applicable_students = total_students - not_applicable

submission_rate = (
    (completed / applicable_students) * 100
    if applicable_students > 0 else 0
)


col7, col8 = st.columns(2)

col7.metric(
    "Average Score",
    f"{average_score:.2f} / {maximum_marks:.2f}"
)

col8.metric(
    "Submission Rate",
    f"{submission_rate:.1f}%"
)


# =========================================================
# STATUS BREAKDOWN
# =========================================================

st.subheader("Status Breakdown")

summary_df = pd.DataFrame({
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

st.dataframe(
    summary_df,
    use_container_width=True,
    hide_index=True
)


# =========================================================
# STUDENT MARKS REPORT
# =========================================================

st.subheader("Student Marks Report")

report_data = []

for student in students:

    student_id = student["id"]
    result = batch_results.get(student_id, {})

    report_data.append({
        "Register Number": student["register_number"],
        "Student Name": student["student_name"],
        "Status": result.get("status", "Pending"),
        "Marks": result.get("total_marks"),
        "Remarks": result.get("remarks") or ""
    })

report_df = pd.DataFrame(report_data)

st.dataframe(
    report_df,
    use_container_width=True,
    hide_index=True
)


# =========================================================
# DOWNLOAD REPORT
# =========================================================

excel_buffer = None

from io import BytesIO

excel_buffer = BytesIO()

with pd.ExcelWriter(
    excel_buffer,
    engine="openpyxl"
) as writer:

    report_df.to_excel(
        writer,
        index=False,
        sheet_name="Marks Report"
    )

    summary_df.to_excel(
        writer,
        index=False,
        sheet_name="Submission Summary"
    )

excel_buffer.seek(0)

st.download_button(
    label="📥 Download Marks Report",
    data=excel_buffer,
    file_name=f"Marks_Report_{selected_batch}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    use_container_width=True
)
