
# --------------------------------------------------
# STUDENT-WISE MANUAL MARKS ENTRY
# --------------------------------------------------
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Student Marks Entry",
    layout="wide"
)

st.header("3. Student-wise Marks Entry")
st.header("3. Student-wise Marks Entry")

st.info(
    "Enter marks directly against each student. "
    "You can update status and remarks in the same table."
)

# Student list upload
st.subheader("Load Student List")

student_file = st.file_uploader(
    "Upload student master Excel (Register Number, Student Name, Student ID)",
    type=["xlsx", "csv"],
    key="student_master_upload"
)

if student_file is not None:

    try:
        if student_file.name.endswith(".csv"):
            student_df = pd.read_csv(student_file)
        else:
            student_df = pd.read_excel(student_file)

        required = [
            "Register Number",
            "Student Name",
            "Student ID"
        ]

        missing = [
            col for col in required
            if col not in student_df.columns
        ]

        if missing:
            st.error(f"Missing columns: {missing}")

        else:
            student_df = student_df[required].copy()

            student_df["Status"] = "Not Started"
            student_df["Marks"] = 0.0
            student_df["Remarks"] = ""

            st.session_state.marks_data = student_df

            st.success(
                f"{len(student_df)} students loaded successfully."
            )

    except Exception as e:
        st.error(f"Upload error: {e}")


# Display all students
if not st.session_state.marks_data.empty:

    st.subheader("Enter Student Marks")

    marks_df = st.session_state.marks_data.copy()

    edited_df = st.data_editor(
        marks_df,
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        disabled=[
            "Register Number",
            "Student Name",
            "Student ID"
        ],
        column_config={
            "Register Number": st.column_config.TextColumn(
                "Register Number"
            ),
            "Student Name": st.column_config.TextColumn(
                "Student Name"
            ),
            "Student ID": st.column_config.TextColumn(
                "Student ID"
            ),
            "Status": st.column_config.SelectboxColumn(
                "Status",
                options=[
                    "Completed",
                    "Incomplete",
                    "Not Started",
                    "Redo"
                ],
                required=True
            ),
            "Marks": st.column_config.NumberColumn(
                "Marks",
                min_value=0,
                max_value=max_marks,
                step=1
            ),
            "Remarks": st.column_config.TextColumn(
                "Remarks"
            )
        },
        key="student_marks_table"
    )

    st.session_state.marks_data = edited_df

    # Summary
    st.subheader("Assessment Summary")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Students", len(edited_df))

    col2.metric(
        "Completed",
        (edited_df["Status"] == "Completed").sum()
    )

    col3.metric(
        "Pending",
        (edited_df["Status"] != "Completed").sum()
    )

    numeric_marks = pd.to_numeric(
        edited_df["Marks"],
        errors="coerce"
    )

    col4.metric(
        "Average Marks",
        round(numeric_marks.mean(), 2)
        if numeric_marks.notna().any()
        else 0
    )

    # Save in current session
    if st.button(
        "Save Marks",
        type="primary",
        use_container_width=True
    ):

        if (
            numeric_marks.isna().any()
            or (numeric_marks < 0).any()
            or (numeric_marks > max_marks).any()
        ):
            st.error("Please correct invalid marks before saving.")

        else:
            st.session_state.marks_data = edited_df.copy()
            st.success("Marks updated in the current session.")

else:
    st.warning(
        "Upload the student master Excel file to display all students here."
    )
