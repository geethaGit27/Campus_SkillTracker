
import streamlit as st
import pandas as pd

from database import (
    initialize_database,
    add_department,
    get_all_departments,
    deactivate_department
)

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Department Management",
    page_icon="🏢",
    layout="wide"
)

# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

initialize_database()

# --------------------------------------------------
# SECURITY CHECK
# --------------------------------------------------

user = st.session_state.get("user")

if not user:
    st.error("Please log in first.")
    st.stop()

if user.get("role") != "Admin":
    st.error("You do not have permission to access this page.")
    st.stop()

# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("🏢 Department Management")
st.caption("Create, view and manage college departments.")

st.divider()

# --------------------------------------------------
# ADD DEPARTMENT
# --------------------------------------------------

st.subheader("➕ Add New Department")

with st.form("add_department_form", clear_on_submit=True):

    col1, col2 = st.columns(2)

    with col1:
        department_name = st.text_input(
            "Department Name",
            placeholder="Example: B.Sc CS with AI"
        )

    with col2:
        department_code = st.text_input(
            "Department Code",
            placeholder="Example: CSAI"
        )

    submitted = st.form_submit_button(
        "Add Department",
        use_container_width=True
    )

    if submitted:

        if not department_name.strip():
            st.warning("Please enter the department name.")

        elif not department_code.strip():
            st.warning("Please enter the department code.")

        else:
            try:
                add_department(
                    department_name.strip(),
                    department_code.strip().upper()
                )

                st.success("Department added successfully!")
                st.rerun()

            except Exception as error:
                st.error(f"Unable to add department: {error}")

st.divider()

# --------------------------------------------------
# FETCH DEPARTMENTS
# --------------------------------------------------

st.subheader("📋 Existing Departments")

try:

    # IMPORTANT:
    # Convert SQLite Row objects into dictionaries.
    # This prevents Streamlit selectbox pickling errors.

    raw_departments = get_all_departments()

    departments = [
        dict(department)
        for department in raw_departments
    ]

except Exception as error:

    st.error(f"Unable to load departments: {error}")
    st.stop()

# --------------------------------------------------
# DEPARTMENT DASHBOARD
# --------------------------------------------------

if departments:

    total_departments = len(departments)

    active_departments = [
        d for d in departments
        if d["is_active"]
    ]

    inactive_departments = [
        d for d in departments
        if not d["is_active"]
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Departments",
        total_departments
    )

    col2.metric(
        "Active Departments",
        len(active_departments)
    )

    col3.metric(
        "Inactive Departments",
        len(inactive_departments)
    )

    st.divider()

    # --------------------------------------------------
    # DEPARTMENT TABLE
    # --------------------------------------------------

    st.subheader("Department Details")

    department_data = [
        {
            "ID": d["id"],
            "Department": d["department_name"],
            "Code": d["department_code"] or "",
            "Status": (
                "Active"
                if d["is_active"]
                else "Inactive"
            )
        }
        for d in departments
    ]

    df = pd.DataFrame(department_data)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # --------------------------------------------------
    # DEACTIVATE DEPARTMENT
    # --------------------------------------------------

    st.subheader("🔒 Deactivate Department")

    if active_departments:

        # Use department IDs as widget options.
        # This avoids passing database objects to Streamlit.

        department_options = {
            d["id"]: d["department_name"]
            for d in active_departments
        }

        selected_id = st.selectbox(
            "Select Department",
            options=list(department_options.keys()),
            format_func=lambda department_id:
                department_options[department_id],
            key="deactivate_department_select"
        )

        st.warning(
            "Deactivating a department may affect its availability "
            "for future assignments. Existing records are not deleted."
        )

        if st.button(
            "Deactivate Selected Department",
            type="primary",
            use_container_width=True
        ):

            try:

                deactivate_department(selected_id)

                st.success(
                    "Department deactivated successfully!"
                )

                st.rerun()

            except Exception as error:

                st.error(
                    f"Unable to deactivate department: {error}"
                )

    else:

        st.info("There are no active departments to deactivate.")

else:

    st.info(
        "No departments have been created yet. "
        "Use the form above to add your first department."
    )

# --------------------------------------------------
# PAGE FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Campus SkillTrack | Department Administration"
)
