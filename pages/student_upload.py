
import streamlit as st
import pandas as pd
from io import BytesIO

from database import (
    get_all_departments,
    get_user_department_ids,
    add_or_update_student,
    get_students
)

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Student Upload",
    page_icon="👨‍🎓",
    layout="wide"
)

user = st.session_state.get("user")

if not user:
    st.error("Please log in first.")
    st.stop()

st.title("👨‍🎓 Student Registration")
st.caption("Upload and manage department-wise student records.")

# --------------------------------------------------
# DEPARTMENT ACCESS
# --------------------------------------------------

departments = [
    dict(d) for d in get_all_departments()
    if d["is_active"]
]

if user["role"] == "Staff":
    assigned_ids = get_user_department_ids(user["id"])

    departments = [
        d for d in departments
        if d["id"] in assigned_ids
    ]

department_options = {
    d["id"]: d["department_name"]
    for d in departments
}

if not department_options:
    st.warning("No departments are available for your account.")
    st.stop()

# --------------------------------------------------
# EXCEL TEMPLATE
# --------------------------------------------------

st.subheader("1. Download Student Excel Template")

template = pd.DataFrame(columns=[
    "Register Number",
    "Student Name",
    "Batch",
    "Academic Year",
    "Section"
])

buffer = BytesIO()

with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
    template.to_excel(
        writer,
        index=False,
        sheet_name="Students"
    )

st.download_button(
    label="Download Student Template",
    data=buffer.getvalue(),
    file_name="CampusSkillTrack_Student_Template.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.info(
    "Fill the template with student details. "
    "Select the department separately during upload."
)

st.divider()

# --------------------------------------------------
# UPLOAD STUDENTS
# --------------------------------------------------

st.subheader("2. Upload Student Details")

department_id = st.selectbox(
    "Select Department",
    list(department_options.keys()),
    format_func=lambda x: department_options[x],
    key="upload_department"
)

uploaded_file = st.file_uploader(
    "Upload Student Excel File",
    type=["xlsx", "xls"],
    key="student_excel"
)

if uploaded_file:

    try:
        df = pd.read_excel(uploaded_file)

        required_columns = [
            "Register Number",
            "Student Name",
            "Batch",
            "Academic Year",
            "Section"
        ]

        missing = [
            col for col in required_columns
            if col not in df.columns
        ]

        if missing:
            st.error(
                "Missing columns: " + ", ".join(missing)
            )
            st.stop()

        df = df[required_columns].copy()

        for col in required_columns:
            df[col] = (
                df[col]
                .fillna("")
                .astype(str)
                .str.strip()
            )

        st.subheader("3. Preview Student Records")

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        valid = (
            (df["Register Number"] != "") &
            (df["Student Name"] != "") &
            (df["Batch"] != "")
        )

        st.write(f"Total rows: {len(df)}")
        st.write(f"Valid rows: {int(valid.sum())}")
        st.write(f"Invalid rows: {int((~valid).sum())}")

        if st.button("Import Students", type="primary"):

            if not valid.any():
                st.error("No valid student records found.")
                st.stop()

            success_count = 0
            errors = []

            for index, row in df[valid].iterrows():

                try:
                    add_or_update_student(
                        department_id=department_id,
                        batch=row["Batch"],
                        register_number=row["Register Number"],
                        student_name=row["Student Name"],
                        academic_year=row["Academic Year"],
                        section=row["Section"]
                    )

                    success_count += 1

                except Exception as error:
                    errors.append(
                        f"Excel row {index + 2}: {error}"
                    )

            st.success(
                f"{success_count} student records imported or updated."
            )

            if errors:
                st.warning("Some records could not be imported.")

                for error in errors:
                    st.write(error)

    except Exception as error:
        st.error(f"Unable to read Excel file: {error}")

st.divider()

# --------------------------------------------------
# STUDENT DIRECTORY
# --------------------------------------------------

st.subheader("4. Student Directory")

selected_department = st.selectbox(
    "Filter Department",
    list(department_options.keys()),
    format_func=lambda x: department_options[x],
    key="directory_department"
)

students = [
    dict(s) for s in get_students(selected_department)
]

if students:

    student_df = pd.DataFrame([
        {
            "Register Number": s["register_number"],
            "Student Name": s["student_name"],
            "Department": s["department_name"],
            "Batch": s["batch"],
            "Academic Year": s["academic_year"] or "",
            "Section": s["section"] or ""
        }
        for s in students
    ])

    st.metric("Total Students", len(students))

    st.dataframe(
        student_df,
        use_container_width=True,
        hide_index=True
    )

    # ----------------------------------------------
    # EXPORT STUDENT DIRECTORY TO EXCEL
    # ----------------------------------------------

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        student_df.to_excel(
            writer,
            index=False,
            sheet_name="Students"
        )

    output.seek(0)

    st.download_button(
        label="Download Student Excel",
        data=output.getvalue(),
        file_name="Student_Directory.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )

else:
    st.info("No students registered for this department yet.")

st.divider()

st.caption("Campus SkillTrack | Student Management")
