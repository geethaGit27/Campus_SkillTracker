
import streamlit as st
import pandas as pd

from database import (
    initialize_database,
    initialize_skill_tables,
    get_all_departments,
    get_all_users,
    get_user_department_ids,
    add_skill,
    get_all_skills,
    update_skill_status
)

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Skill Management",
    page_icon="📚",
    layout="wide"
)

initialize_database()
initialize_skill_tables()

# --------------------------------------------------
# ACCESS CONTROL
# --------------------------------------------------

user = st.session_state.get("user")

if not user:
    st.error("Please log in first.")
    st.stop()

role = user.get("role")

if role not in ["Admin", "Staff"]:
    st.error("You do not have permission to access this page.")
    st.stop()

st.title("📚 Skill Management")
st.caption("Create and manage department-wise skill development programmes.")

# --------------------------------------------------
# FETCH DATABASE DATA
# --------------------------------------------------

try:
    departments = [
        dict(d) for d in get_all_departments()
    ]

    users = [
        dict(u) for u in get_all_users()
    ]

    skills = [
        dict(s) for s in get_all_skills()
    ]

except Exception as error:
    st.error(f"Unable to load data: {error}")
    st.stop()

# --------------------------------------------------
# DEPARTMENT ACCESS
# --------------------------------------------------

departments = [
    d for d in departments
    if d["is_active"]
]

if role == "Admin":

    allowed_departments = departments

else:

    assigned_ids = [
        int(x)
        for x in get_user_department_ids(user["id"])
    ]

    allowed_departments = [
        d for d in departments
        if int(d["id"]) in assigned_ids
    ]

department_options = {
    d["id"]: d["department_name"]
    for d in allowed_departments
}

# --------------------------------------------------
# MENTOR LIST
# --------------------------------------------------

mentors = [
    u for u in users
    if u["role"] == "Staff" and u["is_active"]
]

mentor_options = {
    u["id"]: u["full_name"]
    for u in mentors
}

# --------------------------------------------------
# CREATE NEW SKILL
# --------------------------------------------------

st.subheader("➕ Create New Skill")

if not department_options:

    st.warning("No department is assigned to your account.")

else:

    with st.form("skill_form", clear_on_submit=True):

        department_id = st.selectbox(
            "Department",
            options=list(department_options.keys()),
            format_func=lambda x: department_options[x]
        )

        skill_name = st.text_input(
            "Skill Name",
            placeholder="Example: Java Programming"
        )

        category = st.selectbox(
            "Skill Category",
            [
                "Technical",
                "Aptitude",
                "Communication",
                "Placement",
                "Certification",
                "Domain Specific"
            ]
        )

        description = st.text_area("Skill Description")

        col1, col2 = st.columns(2)

        with col1:

            academic_year = st.selectbox(
                "Academic Year",
                ["2026-2027", "2027-2028", "2028-2029"]
            )

            batch = st.selectbox(
                "Batch",
                ["2024-2027", "2025-2028", "2026-2029"]
            )

        with col2:

            semester = st.selectbox(
                "Semester",
                [
                    "Semester 1",
                    "Semester 2",
                    "Semester 3",
                    "Semester 4",
                    "Semester 5",
                    "Semester 6"
                ]
            )

            sessions = st.number_input(
                "Sessions Per Week",
                min_value=1,
                max_value=10,
                value=2
            )

        mentor_id = st.selectbox(
            "Assigned Mentor",
            options=list(mentor_options.keys()),
            format_func=lambda x: mentor_options[x],
            index=None,
            placeholder="Select mentor"
        ) if mentor_options else None

        submitted = st.form_submit_button(
            "Save Skill",
            use_container_width=True
        )

        if submitted:

            if not skill_name.strip():

                st.error("Please enter a skill name.")

            else:

                try:

                    add_skill(
                        department_id,
                        skill_name.strip(),
                        category,
                        description.strip(),
                        academic_year,
                        batch,
                        semester,
                        int(sessions),
                        mentor_id
                    )

                    st.success("Skill created successfully!")
                    st.rerun()

                except Exception as error:

                    st.error(f"Unable to save skill: {error}")

st.divider()

# --------------------------------------------------
# REFRESH SKILL DIRECTORY
# --------------------------------------------------

try:

    skills = [
        dict(s) for s in get_all_skills()
    ]

except Exception as error:

    st.error(f"Unable to retrieve skills: {error}")
    st.stop()

if role == "Staff":

    assigned_ids = [
        int(x)
        for x in get_user_department_ids(user["id"])
    ]

    skills = [
        s for s in skills
        if int(s["department_id"]) in assigned_ids
    ]

# --------------------------------------------------
# SKILL DIRECTORY
# --------------------------------------------------

st.subheader("📋 Skill Directory")

if skills:

    skill_data = []

    for s in skills:

        skill_data.append({

            "Skill ID": s["id"],
            "Department": s["department_name"],
            "Skill": s["skill_name"],
            "Category": s["category"],
            "Batch": s["batch"],
            "Semester": s["semester"],
            "Sessions / Week": s["sessions_per_week"],
            "Mentor": s["mentor_name"] or "Not assigned",
            "Status": "Active" if s["is_active"] else "Inactive"

        })

    df = pd.DataFrame(skill_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(f"Total skills: {len(skills)}")

    st.divider()

    # --------------------------------------------------
    # UPDATE SKILL STATUS
    # --------------------------------------------------

    st.subheader("🔐 Update Skill Status")

    skill_options = {
        int(s["id"]): (
            f'{s["skill_name"]} - {s["department_name"]}'
        )
        for s in skills
    }

    selected_skill_id = st.selectbox(
        "Select Skill",
        options=list(skill_options.keys()),
        format_func=lambda x: skill_options[x],
        key="skill_status_selection"
    )

    selected_record = next(
        s for s in skills
        if int(s["id"]) == selected_skill_id
    )

    current_status = (
        "Active"
        if selected_record["is_active"]
        else "Inactive"
    )

    st.write(f"Current Status: **{current_status}**")

    new_status = st.radio(
        "Change Status To",
        ["Active", "Inactive"],
        index=0 if current_status == "Active" else 1,
        horizontal=True,
        key=f"new_skill_status_{selected_skill_id}"
    )

    if new_status == current_status:

        st.info("The selected skill already has this status.")

    else:

        if st.button(
            "Update Skill Status",
            type="primary",
            use_container_width=True,
            key="update_skill_status_button"
        ):

            try:

                # Update database
                update_skill_status(
                    selected_skill_id,
                    new_status == "Active"
                )

                st.success(
                    f"{selected_record['skill_name']} "
                    f"status changed to {new_status}."
                )

                st.rerun()

            except Exception as error:

                st.error(
                    f"Unable to update skill status: {error}"
                )

else:

    st.info("No skills have been created yet.")

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption("Campus SkillTrack | Skill Administration")
