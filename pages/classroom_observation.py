
import streamlit as st
import pandas as pd

from datetime import date, timedelta
from io import BytesIO

from database import (
    get_connection,
    get_all_departments,
    get_all_users,
    get_user_department_ids
)


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Classroom Observation",
    page_icon="🏫",
    layout="wide"
)

st.title("🏫 Classroom Observation & Corrective Action")
st.caption("Monitor classroom delivery, teaching quality and improvement actions.")


# =====================================================
# LOGIN
# =====================================================

user = st.session_state.get("user")

if user is None:
    st.warning("Please log in.")
    st.stop()

user_id = user["id"]
role = user["role"]

if role not in ["Admin", "Staff", "Management"]:
    st.error("Access denied.")
    st.stop()


# =====================================================
# CREATE OBSERVATION TABLE
# =====================================================

def initialize_observation_table():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS classroom_observations (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                department_id INTEGER NOT NULL,

                staff_id INTEGER NOT NULL,

                observation_date TEXT NOT NULL,

                subject TEXT NOT NULL,

                batch TEXT,

                session_time TEXT,

                preparation TEXT,

                explanation TEXT,

                student_engagement TEXT,

                practical_activity TEXT,

                time_management TEXT,

                assessment_feedback TEXT,

                strengths TEXT,

                improvement_areas TEXT,

                overall_comments TEXT,

                corrective_action TEXT,

                action_owner TEXT,

                due_date TEXT,

                action_status TEXT DEFAULT 'Pending',

                follow_up_remarks TEXT,

                observed_by INTEGER,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)


initialize_observation_table()


# =====================================================
# DATABASE FUNCTIONS
# =====================================================

def get_observations():

    with get_connection() as conn:

        return pd.read_sql_query("""
            SELECT
                o.*,
                d.department_name,
                u.full_name AS staff_name,
                observer.full_name AS observer_name

            FROM classroom_observations o

            LEFT JOIN departments d
                ON o.department_id = d.id

            LEFT JOIN users u
                ON o.staff_id = u.id

            LEFT JOIN users observer
                ON o.observed_by = observer.id

            ORDER BY o.observation_date DESC, o.id DESC
        """, conn)


def save_observation(data):

    with get_connection() as conn:

        conn.execute("""
            INSERT INTO classroom_observations (

                department_id,
                staff_id,
                observation_date,
                subject,
                batch,
                session_time,
                preparation,
                explanation,
                student_engagement,
                practical_activity,
                time_management,
                assessment_feedback,
                strengths,
                improvement_areas,
                overall_comments,
                corrective_action,
                action_owner,
                due_date,
                action_status,
                observed_by

            )

            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            data["department_id"],
            data["staff_id"],
            data["observation_date"],
            data["subject"],
            data["batch"],
            data["session_time"],
            data["preparation"],
            data["explanation"],
            data["student_engagement"],
            data["practical_activity"],
            data["time_management"],
            data["assessment_feedback"],
            data["strengths"],
            data["improvement_areas"],
            data["overall_comments"],
            data["corrective_action"],
            data["action_owner"],
            data["due_date"],
            data["action_status"],
            data["observed_by"]
        ))


def update_action(
    observation_id,
    action_status,
    follow_up_remarks,
    corrective_action,
    action_owner,
    due_date
):

    with get_connection() as conn:

        conn.execute("""
            UPDATE classroom_observations

            SET
                action_status = ?,
                follow_up_remarks = ?,
                corrective_action = ?,
                action_owner = ?,
                due_date = ?,
                updated_at = CURRENT_TIMESTAMP

            WHERE id = ?
        """, (
            action_status,
            follow_up_remarks,
            corrective_action,
            action_owner,
            due_date,
            observation_id
        ))


# =====================================================
# LOAD DEPARTMENTS AND USERS
# =====================================================

departments = [
    dict(d) for d in get_all_departments()
    if d["is_active"] == 1
]

users = [
    dict(u) for u in get_all_users()
    if u["is_active"] == 1
]

staff_users = [
    u for u in users
    if u["role"] == "Staff"
]

if role == "Staff":

    assigned_ids = get_user_department_ids(user_id)

    departments = [
        d for d in departments
        if d["id"] in assigned_ids
    ]

    # Staff can record observations only for their
    # assigned departments. They can observe other staff
    # in those departments, if authorized by the college.

if not departments:
    st.warning("No departments are available.")
    st.stop()

department_options = {
    d["department_name"]: d["id"]
    for d in departments
}

department_ids = [d["id"] for d in departments]


# =====================================================
# TABS
# =====================================================

tab1, tab2, tab3 = st.tabs([
    "➕ New Observation",
    "📋 Observation Records",
    "🎯 Corrective Action Follow-up"
])


# =====================================================
# TAB 1 - NEW OBSERVATION
# =====================================================

with tab1:

    if role == "Management":

        st.info("Management access is read-only. You can review observations and actions in the other tabs.")

    else:

        st.subheader("Record Classroom Observation")

        with st.form("observation_form"):

            col1, col2 = st.columns(2)

            with col1:

                selected_department = st.selectbox(
                    "Department",
                    list(department_options.keys())
                )

                selected_date = st.date_input(
                    "Observation Date",
                    value=date.today()
                )

                staff_in_department = [
                    s for s in staff_users
                    if (
                        role == "Admin"
                        or department_options[selected_department]
                        in get_user_department_ids(s["id"])
                    )
                ]

                if staff_in_department:

                    staff_options = {
                        s["full_name"]: s["id"]
                        for s in staff_in_department
                    }

                    selected_staff = st.selectbox(
                        "Staff / Mentor Observed",
                        list(staff_options.keys())
                    )

                else:

                    st.warning("No staff are allocated to this department.")
                    selected_staff = None

            with col2:

                subject = st.text_input(
                    "Subject / Skill",
                    placeholder="Example: Java Programming"
                )

                batch = st.text_input(
                    "Batch / Class",
                    placeholder="Example: 2026-2029"
                )

                session_time = st.selectbox(
                    "Session Shift",
                    [
                        "Morning",
                        "Afternoon",
                        "Full Day",
                        "Other"
                    ]
                )

            st.divider()

            st.markdown("### Classroom Observation Parameters")

            col1, col2 = st.columns(2)

            with col1:

                preparation = st.selectbox(
                    "1. Session Preparation",
                    [
                        "Excellent",
                        "Good",
                        "Satisfactory",
                        "Needs Improvement",
                        "Not Observed"
                    ]
                )

                explanation = st.selectbox(
                    "2. Subject Explanation",
                    [
                        "Excellent",
                        "Good",
                        "Satisfactory",
                        "Needs Improvement",
                        "Not Observed"
                    ]
                )

                student_engagement = st.selectbox(
                    "3. Student Engagement",
                    [
                        "Excellent",
                        "Good",
                        "Satisfactory",
                        "Needs Improvement",
                        "Not Observed"
                    ]
                )

            with col2:

                practical_activity = st.selectbox(
                    "4. Practical / Individual Participation",
                    [
                        "Excellent",
                        "Good",
                        "Satisfactory",
                        "Needs Improvement",
                        "Not Observed"
                    ]
                )

                time_management = st.selectbox(
                    "5. Time Management",
                    [
                        "Excellent",
                        "Good",
                        "Satisfactory",
                        "Needs Improvement",
                        "Not Observed"
                    ]
                )

                assessment_feedback = st.selectbox(
                    "6. Assessment and Feedback",
                    [
                        "Excellent",
                        "Good",
                        "Satisfactory",
                        "Needs Improvement",
                        "Not Observed"
                    ]
                )

            st.divider()

            st.markdown("### Observation Notes")

            strengths = st.text_area(
                "Positive Observations / Strengths",
                placeholder="What went well during the session?"
            )

            improvement_areas = st.text_area(
                "Areas for Improvement",
                placeholder="What needs improvement?"
            )

            overall_comments = st.text_area(
                "Overall Observation Comments",
                placeholder="Enter your overall feedback."
            )

            st.divider()

            st.markdown("### Corrective Action")

            corrective_action = st.text_area(
                "Recommended Action",
                placeholder="What action needs to be taken?"
            )

            col1, col2, col3 = st.columns(3)

            with col1:

                action_owner = st.text_input(
                    "Action Owner",
                    placeholder="Staff name"
                )

            with col2:

                due_date = st.date_input(
                    "Target Completion Date",
                    value=date.today() + timedelta(days=7)
                )

            with col3:

                action_status = st.selectbox(
                    "Action Status",
                    [
                        "Pending",
                        "In Progress",
                        "Completed"
                    ]
                )

            submit = st.form_submit_button(
                "💾 Save Observation",
                use_container_width=True
            )

            if submit:

                if selected_staff is None:

                    st.error("Select a staff member.")

                elif not subject.strip():

                    st.error("Please enter the subject or skill.")

                else:

                    try:

                        save_observation({

                            "department_id": department_options[selected_department],

                            "staff_id": staff_options[selected_staff],

                            "observation_date": selected_date.isoformat(),

                            "subject": subject.strip(),

                            "batch": batch.strip(),

                            "session_time": session_time,

                            "preparation": preparation,

                            "explanation": explanation,

                            "student_engagement": student_engagement,

                            "practical_activity": practical_activity,

                            "time_management": time_management,

                            "assessment_feedback": assessment_feedback,

                            "strengths": strengths,

                            "improvement_areas": improvement_areas,

                            "overall_comments": overall_comments,

                            "corrective_action": corrective_action,

                            "action_owner": action_owner,

                            "due_date": due_date.isoformat(),

                            "action_status": action_status,

                            "observed_by": user_id

                        })

                        st.success("Observation saved successfully!")
                        st.rerun()

                    except Exception as e:

                        st.error(f"Unable to save observation: {e}")


# =====================================================
# LOAD OBSERVATIONS
# =====================================================

observations = get_observations()

if not observations.empty:

    observations = observations[
        observations["department_id"].isin(department_ids)
    ]


# =====================================================
# TAB 2 - OBSERVATION RECORDS
# =====================================================

with tab2:

    st.subheader("Classroom Observation Records")

    if observations.empty:

        st.info("No observation records available.")

    else:

        filter_col1, filter_col2 = st.columns(2)

        with filter_col1:

            dept_filter = st.selectbox(
                "Filter Department",
                ["All"] + sorted(
                    observations["department_name"].dropna().unique().tolist()
                ),
                key="obs_dept_filter"
            )

        with filter_col2:

            staff_filter = st.selectbox(
                "Filter Staff",
                ["All"] + sorted(
                    observations["staff_name"].dropna().unique().tolist()
                ),
                key="obs_staff_filter"
            )

        display_df = observations.copy()

        if dept_filter != "All":

            display_df = display_df[
                display_df["department_name"] == dept_filter
            ]

        if staff_filter != "All":

            display_df = display_df[
                display_df["staff_name"] == staff_filter
            ]

        columns_to_show = [
            "id",
            "observation_date",
            "department_name",
            "staff_name",
            "subject",
            "batch",
            "overall_comments",
            "action_status"
        ]

        display_df = display_df[columns_to_show].rename(
            columns={
                "id": "ID",
                "observation_date": "Date",
                "department_name": "Department",
                "staff_name": "Staff",
                "subject": "Subject",
                "batch": "Batch",
                "overall_comments": "Comments",
                "action_status": "Action Status"
            }
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("### View Observation Details")

        selected_record_id = st.selectbox(
            "Select Observation ID",
            display_df["ID"].tolist()
        )

        selected_record = observations[
            observations["id"] == selected_record_id
        ].iloc[0]

        st.write("**Staff:**", selected_record["staff_name"])
        st.write("**Department:**", selected_record["department_name"])
        st.write("**Subject:**", selected_record["subject"])
        st.write("**Date:**", selected_record["observation_date"])

        st.write("**Session Preparation:**", selected_record["preparation"])
        st.write("**Subject Explanation:**", selected_record["explanation"])
        st.write("**Student Engagement:**", selected_record["student_engagement"])
        st.write("**Practical Activity:**", selected_record["practical_activity"])
        st.write("**Time Management:**", selected_record["time_management"])
        st.write("**Assessment Feedback:**", selected_record["assessment_feedback"])

        st.write("**Strengths:**", selected_record["strengths"])
        st.write("**Improvement Areas:**", selected_record["improvement_areas"])
        st.write("**Overall Comments:**", selected_record["overall_comments"])

        st.write("**Corrective Action:**", selected_record["corrective_action"])
        st.write("**Action Owner:**", selected_record["action_owner"])
        st.write("**Due Date:**", selected_record["due_date"])
        st.write("**Action Status:**", selected_record["action_status"])

        st.write("**Follow-up Remarks:**", selected_record["follow_up_remarks"])


# =====================================================
# TAB 3 - CORRECTIVE ACTION FOLLOW-UP
# =====================================================

with tab3:

    st.subheader("Corrective Action Monitoring")

    if observations.empty:

        st.info("No observations available.")

    else:

        actions = observations[
            observations["corrective_action"].fillna("").str.strip() != ""
        ].copy()

        if actions.empty:

            st.info("No corrective actions have been assigned yet.")

        else:

            total_actions = len(actions)

            pending_actions = int(
                (actions["action_status"] == "Pending").sum()
            )

            progress_actions = int(
                (actions["action_status"] == "In Progress").sum()
            )

            completed_actions = int(
                (actions["action_status"] == "Completed").sum()
            )

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Total Actions", total_actions)
            c2.metric("Pending", pending_actions)
            c3.metric("In Progress", progress_actions)
            c4.metric("Completed", completed_actions)

            st.divider()

            actions["due_date_parsed"] = pd.to_datetime(
                actions["due_date"],
                errors="coerce"
            )

            overdue = actions[
                (actions["action_status"] != "Completed")
                & (actions["due_date_parsed"].dt.date < date.today())
            ]

            st.metric("Overdue Actions", len(overdue))

            if not overdue.empty:

                st.warning("Some corrective actions have crossed their target dates.")

                st.dataframe(
                    overdue[
                        [
                            "department_name",
                            "staff_name",
                            "corrective_action",
                            "action_owner",
                            "due_date",
                            "action_status"
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True
                )

            st.divider()

            st.markdown("### Update Corrective Action")

            editable_ids = actions["id"].tolist()

            selected_action_id = st.selectbox(
                "Select Action ID",
                editable_ids,
                format_func=lambda x: (
                    f"#{x} - "
                    f"{actions.loc[actions['id'] == x, 'staff_name'].iloc[0]} - "
                    f"{actions.loc[actions['id'] == x, 'subject'].iloc[0]}"
                )
            )

            selected_action = actions[
                actions["id"] == selected_action_id
            ].iloc[0]

            with st.form("update_action_form"):

                st.write("**Corrective Action:**")
                st.write(selected_action["corrective_action"])

                new_action = st.text_area(
                    "Update Action Description",
                    value=selected_action["corrective_action"] or ""
                )

                new_owner = st.text_input(
                    "Action Owner",
                    value=selected_action["action_owner"] or ""
                )

                current_due_date = pd.to_datetime(
                    selected_action["due_date"],
                    errors="coerce"
                )

                if pd.isna(current_due_date):
                    current_due_date = pd.Timestamp(date.today())

                new_due_date = st.date_input(
                    "Revised Target Date",
                    value=current_due_date.date()
                )

                status_options = [
                    "Pending",
                    "In Progress",
                    "Completed"
                ]

                current_status = selected_action["action_status"]

                if current_status not in status_options:
                    current_status = "Pending"

                new_status = st.selectbox(
                    "Action Status",
                    status_options,
                    index=status_options.index(current_status)
                )

                follow_up = st.text_area(
                    "Follow-up Remarks",
                    value=selected_action["follow_up_remarks"] or "",
                    placeholder="Record follow-up discussion or verification."
                )

                update_button = st.form_submit_button(
                    "Update Corrective Action",
                    use_container_width=True
                )

                if update_button:

                    if role == "Management":

                        st.error("Management access is read-only.")

                    else:

                        try:

                            update_action(
                                observation_id=selected_action_id,
                                action_status=new_status,
                                follow_up_remarks=follow_up,
                                corrective_action=new_action,
                                action_owner=new_owner,
                                due_date=new_due_date.isoformat()
                            )

                            st.success("Corrective action updated successfully!")
                            st.rerun()

                        except Exception as e:

                            st.error(f"Unable to update action: {e}")


# =====================================================
# EXCEL EXPORT
# =====================================================

st.divider()

st.subheader("Download Observation Report")

if not observations.empty:

    export_columns = [
        "observation_date",
        "department_name",
        "staff_name",
        "subject",
        "batch",
        "preparation",
        "explanation",
        "student_engagement",
        "practical_activity",
        "time_management",
        "assessment_feedback",
        "strengths",
        "improvement_areas",
        "overall_comments",
        "corrective_action",
        "action_owner",
        "due_date",
        "action_status",
        "follow_up_remarks"
    ]

    export_df = observations[export_columns].copy()

    export_df.columns = [
        "Date",
        "Department",
        "Staff",
        "Subject",
        "Batch",
        "Preparation",
        "Explanation",
        "Student Engagement",
        "Practical Activity",
        "Time Management",
        "Assessment Feedback",
        "Strengths",
        "Improvement Areas",
        "Overall Comments",
        "Corrective Action",
        "Action Owner",
        "Due Date",
        "Action Status",
        "Follow-up Remarks"
    ]

    buffer = BytesIO()

    with pd.ExcelWriter(
        buffer,
        engine="openpyxl"
    ) as writer:

        export_df.to_excel(
            writer,
            index=False,
            sheet_name="Observation Report"
        )

    buffer.seek(0)

    st.download_button(
        "📥 Download Classroom Observation Excel",
        data=buffer,
        file_name="Classroom_Observation_Report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )

else:

    st.info("Observation data will appear here after the first record is saved.")


st.caption("Campus SkillTrack | Classroom Observation & Corrective Action")
