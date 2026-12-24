
import streamlit as st
import pandas as pd

from database import (
    initialize_database,
    create_user,
    get_all_departments,
    get_staff_users,
    get_all_users,
    assign_staff_departments,
    get_user_department_ids,
    get_staff_department_details,
    set_user_active_status
)

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Staff Management",
    page_icon="👥",
    layout="wide"
)

initialize_database()

# --------------------------------------------------
# ACCESS CONTROL
# --------------------------------------------------

user = st.session_state.get("user")

if not user:
    st.error("Please log in first.")
    st.stop()

if user.get("role") != "Admin":
    st.error("Only Admin can manage staff accounts.")
    st.stop()

# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.title("👥 Staff Management")
st.caption(
    "Create staff login accounts, assign departments "
    "and manage staff access."
)

st.divider()

# --------------------------------------------------
# FETCH DATABASE RECORDS
# CONVERT SQLITE ROW OBJECTS TO DICTIONARIES
# --------------------------------------------------

try:

    departments = [
        dict(d)
        for d in get_all_departments()
    ]

    staff_members = [
        dict(s)
        for s in get_staff_users()
    ]

    all_users = [
        dict(u)
        for u in get_all_users()
    ]

    department_details = [
        dict(d)
        for d in get_staff_department_details()
    ]

except Exception as error:

    st.error(f"Unable to load staff data: {error}")
    st.stop()


# --------------------------------------------------
# FILTER ACTIVE DEPARTMENTS
# --------------------------------------------------

active_departments = [
    d for d in departments
    if d["is_active"]
]

# Department ID to Department Name mapping
department_options = {
    d["id"]: d["department_name"]
    for d in active_departments
}

# --------------------------------------------------
# CREATE STAFF ACCOUNT
# --------------------------------------------------

st.subheader("➕ Create Staff Account")

if not active_departments:

    st.warning(
        "Please create at least one active department "
        "before adding staff."
    )

else:

    with st.form("create_staff_form", clear_on_submit=True):

        col1, col2 = st.columns(2)

        with col1:

            full_name = st.text_input(
                "Staff Name",
                placeholder="Enter full name"
            )

            username = st.text_input(
                "Username",
                placeholder="Example: jaisha.priyam"
            )

        with col2:

            password = st.text_input(
                "Temporary Password",
                type="password",
                help="Use at least 8 characters."
            )

            confirm_password = st.text_input(
                "Confirm Temporary Password",
                type="password"
            )

        selected_departments = st.multiselect(
            "Assign Department(s)",
            options=list(department_options.keys()),
            format_func=lambda d: department_options[d],
            key="create_staff_departments"
        )

        submitted = st.form_submit_button(
            "Create Staff Account",
            use_container_width=True
        )

        if submitted:

            full_name = full_name.strip()
            username = username.strip().lower()

            if not full_name or not username:

                st.error(
                    "Please enter the staff name and username."
                )

            elif len(password) < 8:

                st.error(
                    "Password must contain at least 8 characters."
                )

            elif password != confirm_password:

                st.error("Passwords do not match.")

            elif not selected_departments:

                st.error("Assign at least one department.")

            elif any(
                u["username"].lower() == username
                for u in all_users
            ):

                st.error("This username already exists.")

            else:

                try:

                    # Create staff login account
                    create_user(
                        full_name=full_name,
                        username=username,
                        password=password,
                        role="Staff"
                    )

                    # Refresh users after account creation
                    updated_users = [
                        dict(u)
                        for u in get_all_users()
                    ]

                    staff_account = next(
                        (
                            u for u in updated_users
                            if u["username"].lower() == username
                        ),
                        None
                    )

                    if not staff_account:

                        st.error(
                            "Staff account created, but account ID "
                            "could not be retrieved. Please check the "
                            "staff directory before trying again."
                        )

                    else:

                        # Selected values are already department IDs
                        assign_staff_departments(
                            staff_account["id"],
                            selected_departments
                        )

                        st.success(
                            f"Staff account created for {full_name}."
                        )

                        st.rerun()

                except Exception as error:

                    st.error(
                        f"Unable to create staff account: {error}"
                    )


st.divider()

# --------------------------------------------------
# STAFF DIRECTORY
# --------------------------------------------------

st.subheader("📋 Staff Directory")

if staff_members:

    rows = []

    for staff in staff_members:

        assigned = [
            item["department_name"]
            for item in department_details
            if item["staff_id"] == staff["id"]
            and item["department_name"]
        ]

        rows.append({

            "Staff ID": staff["id"],

            "Staff Name": staff["full_name"],

            "Username": staff["username"],

            "Departments": (
                ", ".join(assigned)
                if assigned
                else "Not assigned"
            ),

            "Status": (
                "Active"
                if staff["is_active"]
                else "Inactive"
            )

        })

    staff_df = pd.DataFrame(rows)

    st.dataframe(
        staff_df,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f"Total staff accounts: {len(staff_members)}"
    )

else:

    st.info("No staff accounts created yet.")


st.divider()

# --------------------------------------------------
# UPDATE STAFF DEPARTMENT ALLOCATION
# --------------------------------------------------

st.subheader("🔄 Update Staff Department Allocation")

active_staff = [
    s for s in staff_members
    if s["is_active"]
]

if active_staff and active_departments:

    # Use staff IDs rather than SQLite Row objects
    staff_options = {
        s["id"]: f'{s["full_name"]} ({s["username"]})'
        for s in active_staff
    }

    selected_staff_id = st.selectbox(
        "Select Staff Member",
        options=list(staff_options.keys()),
        format_func=lambda staff_id: staff_options[staff_id],
        key="allocation_staff"
    )

    try:

        current_ids = [
            int(department_id)
            for department_id in get_user_department_ids(
                selected_staff_id
            )
        ]

        valid_department_ids = list(
            department_options.keys()
        )

        default_ids = [
            department_id
            for department_id in valid_department_ids
            if department_id in current_ids
        ]

        selected_ids = st.multiselect(
            "Select assigned departments",
            options=valid_department_ids,
            default=default_ids,
            format_func=lambda department_id:
                department_options[department_id],
            key=f"allocation_{selected_staff_id}"
        )

        if st.button(
            "Save Department Allocation",
            use_container_width=True
        ):

            try:

                assign_staff_departments(
                    selected_staff_id,
                    selected_ids
                )

                st.success(
                    "Department allocation updated successfully."
                )

                st.rerun()

            except Exception as error:

                st.error(
                    f"Unable to update allocation: {error}"
                )

    except Exception as error:

        st.error(
            f"Unable to retrieve current department allocation: {error}"
        )

elif not active_staff:

    st.info("No active staff members available.")

else:

    st.info("No active departments available.")


st.divider()

# --------------------------------------------------
# ACTIVATE / DEACTIVATE STAFF
# --------------------------------------------------

st.subheader("🔐 Staff Account Status")

if staff_members:

    # Use staff IDs instead of SQLite Row objects
    all_staff_options = {
        s["id"]: f'{s["full_name"]} ({s["username"]})'
        for s in staff_members
    }

    status_staff_id = st.selectbox(
        "Select Staff Account",
        options=list(all_staff_options.keys()),
        format_func=lambda staff_id:
            all_staff_options[staff_id],
        key="status_staff"
    )

    status_staff = next(
        s for s in staff_members
        if s["id"] == status_staff_id
    )

    new_status = st.radio(
        "Account Status",
        ["Active", "Inactive"],
        index=0 if status_staff["is_active"] else 1,
        horizontal=True,
        key=f"status_radio_{status_staff_id}"
    )

    if st.button(
        "Update Staff Status",
        use_container_width=True
    ):

        try:

            set_user_active_status(
                status_staff_id,
                new_status == "Active"
            )

            st.success(
                f"Account status updated to {new_status}."
            )

            st.rerun()

        except Exception as error:

            st.error(
                f"Unable to update status: {error}"
            )

else:

    st.info("No staff accounts available.")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Campus SkillTrack | Staff Administration"
)
