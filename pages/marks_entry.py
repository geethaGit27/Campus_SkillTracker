
import streamlit as st
import pandas as pd
from io import BytesIO

# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Marks Entry | Campus SkillTrack",
    page_icon="📊",
    layout="wide"
)

# =====================================================
# SESSION STATE INITIALIZATION
# =====================================================

COLUMNS = [
    "Register Number",
    "Student Name",
    "Student ID",
    "Status",
    "Marks",
    "Remarks"
]

if "marks_data" not in st.session_state:
    st.session_state.marks_data = pd.DataFrame(columns=COLUMNS)

if "marks_saved" not in st.session_state:
    st.session_state.marks_saved = False


# =====================================================
# HELPER FUNCTIONS
# =====================================================

def normalize_columns(df):

    df.columns = df.columns.astype(str).str.strip()

    # Support common Excel column names
    rename_map = {
        "Register No": "Register Number",
        "Reg No": "Register Number",
        "Register Number": "Register Number",
        "Name": "Student Name",
        "Student": "Student Name",
        "ID": "Student ID"
    }

    df = df.rename(columns=rename_map)

    return df


def prepare_student_data(df):

    df = normalize_columns(df)

    for col in COLUMNS:
        if col not in df.columns:
            df[col] = ""

    df = df[COLUMNS].copy()

    df["Register Number"] = df["Register Number"].fillna("").astype(str)
    df["Student Name"] = df["Student Name"].fillna("").astype(str)
    df["Student ID"] = df["Student ID"].fillna("").astype(str)
    df["Status"] = df["Status"].fillna("Not Started")
    df["Marks"] = pd.to_numeric(df["Marks"], errors="coerce")
    df["Remarks"] = df["Remarks"].fillna("").astype(str)

    return df


def validate_marks(df):

    errors = []

    if df["Student Name"].astype(str).str.strip().eq("").any():
        errors.append("Some student names are missing.")

    if df["Register Number"].astype(str).str.strip().eq("").any():
        errors.append("Some register numbers are missing.")

    if df["Register Number"].duplicated().any():
        errors.append("Duplicate register numbers found.")

    if (df["Marks"].dropna() < 0).any():
        errors.append("Marks cannot be negative.")

    return errors


def create_excel(df):

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(
            writer,
            index=False,
            sheet_name="Marks Entry"
        )

    output.seek(0)

    return output


# =====================================================
# PAGE HEADER
# =====================================================

st.title("📊 Student Marks Entry")

st.caption("Campus SkillTrack | Academic Assessment Management")

st.divider()


# =====================================================
# ASSESSMENT DETAILS
# =====================================================

st.subheader("1. Assessment Details")

col1, col2, col3 = st.columns(3)

with col1:
    department = st.selectbox(
        "Department",
        [
            "B.Sc CS with AI",
            "B.Sc DS and AI",
            "B.Com Fintech and AI",
            "BBA Digital Marketing and Business Analytics",
            "BBA Fashion Management",
            "BBA Airport and Airline Management",
            "B.Sc Cloud Computing",
            "B.Com Banking and Fintech"
        ]
    )

with col2:
    year = st.selectbox(
        "Year",
        ["I Year", "II Year", "III Year"]
    )

with col3:
    assessment_name = st.text_input(
        "Assessment Name",
        placeholder="Example: CAT 1 / Aptitude Test 1"
    )


# =====================================================
# STUDENT MASTER UPLOAD
# =====================================================

st.divider()

st.subheader("2. Upload Student List")

st.write(
    "Upload the student master Excel or CSV file "
    "to display all students in the marks entry table."
)

student_file = st.file_uploader(
    "Upload Student Master",
    type=["xlsx", "xls", "csv"],
    key="student_master"
)

if student_file is not None:

    try:

        if student_file.name.endswith(".csv"):
            uploaded_df = pd.read_csv(
                student_file,
                dtype=str
            )
        else:
            uploaded_df = pd.read_excel(
                student_file,
                dtype=str
            )

        student_df = prepare_student_data(uploaded_df)

        if "Register Number" not in student_df.columns:
            st.error("Register Number column is required.")
        else:

            st.session_state.marks_data = student_df
            st.session_state.marks_saved = False

            st.success(
                f"{len(student_df)} students loaded successfully!"
            )

    except Exception as e:

        st.error(f"Unable to read file: {e}")


# =====================================================
# MARKS ENTRY TABLE
# =====================================================

st.divider()

st.subheader("3. Student-wise Marks Entry")

if not st.session_state.marks_data.empty:

    st.info(
        f"Total Students: {len(st.session_state.marks_data)}"
    )

    edited_df = st.data_editor(
        st.session_state.marks_data,
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        key="marks_editor",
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
                    "Not Started",
                    "Completed",
                    "Absent",
                    "Redo"
                ],
                required=True
            ),

            "Marks": st.column_config.NumberColumn(
                "Marks",
                min_value=0,
                step=1,
                format="%.2f"
            ),

            "Remarks": st.column_config.TextColumn(
                "Remarks"
            )
        }
    )

    # Save edited table in session state
    st.session_state.marks_data = edited_df.copy()

    # =================================================
    # SAVE MARKS
    # =================================================

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "💾 Save Marks",
            type="primary",
            use_container_width=True
        ):

            errors = validate_marks(edited_df)

            if errors:

                for error in errors:
                    st.error(error)

            else:

                st.session_state.marks_data = edited_df.copy()
                st.session_state.marks_saved = True

                st.success("Marks saved in the current session.")

    with col2:

        if st.button(
            "🔄 Clear Marks",
            use_container_width=True
        ):

            st.session_state.marks_data["Marks"] = None
            st.session_state.marks_data["Status"] = "Not Started"
            st.session_state.marks_data["Remarks"] = ""

            st.session_state.marks_saved = False

            st.rerun()


    # =================================================
    # SUMMARY
    # =================================================

    st.divider()

    st.subheader("4. Marks Summary")

    current_df = st.session_state.marks_data

    total_students = len(current_df)

    marks_entered = current_df["Marks"].notna().sum()

    completed = (
        current_df["Status"] == "Completed"
    ).sum()

    absent = (
        current_df["Status"] == "Absent"
    ).sum()

    redo = (
        current_df["Status"] == "Redo"
    ).sum()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Students", total_students)
    c2.metric("Marks Entered", int(marks_entered))
    c3.metric("Completed", int(completed))
    c4.metric("Absent", int(absent))

    st.metric("Students for Redo", int(redo))

    # =================================================
    # EXPORT
    # =================================================

    st.divider()

    st.subheader("5. Export Marks")

    excel_file = create_excel(
        st.session_state.marks_data
    )

    st.download_button(
        label="📥 Download Excel",
        data=excel_file,
        file_name="Campus_SkillTrack_Marks.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )

    csv_file = st.session_state.marks_data.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="📥 Download CSV",
        data=csv_file,
        file_name="Campus_SkillTrack_Marks.csv",
        mime="text/csv",
        use_container_width=True
    )

else:

    st.warning(
        "Please upload the student master Excel or CSV file "
        "to begin marks entry."
    )
