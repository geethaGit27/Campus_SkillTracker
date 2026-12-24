
import streamlit as st

from database import (
    initialize_database,
    user_count,
    create_user,
    authenticate_user
)

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Campus SkillTrack",
    page_icon="🎓",
    layout="wide"
)
from ui import apply_theme, show_branding

apply_theme()
show_branding()

from pathlib import Path
import streamlit as st

# Load custom CSS
def load_custom_css():
    css_path = Path(__file__).parent / "style.css"

    if css_path.exists():
        with open(css_path, "r", encoding="utf-8") as file:
            st.markdown(
                f"<style>{file.read()}</style>",
                unsafe_allow_html=True
            )

load_custom_css()


# Initialize database
initialize_database()
from database import initialize_skill_tables

initialize_skill_tables()
from database import upgrade_skills_table

upgrade_skills_table()
from database import upgrade_student_table
upgrade_student_table()

# Session state
if "user" not in st.session_state:
    st.session_state.user = None


# --------------------------------------------------
# APPLICATION HEADER
# --------------------------------------------------

def show_header():
    st.title("🎓 Campus SkillTrack")
    st.caption("College Skill Development & Performance Monitoring System")
    st.divider()


# --------------------------------------------------
# FIRST-TIME ADMIN SETUP
# --------------------------------------------------

def first_admin_setup():

    st.title("🎓 Campus SkillTrack")
    st.subheader("Initial Administrator Setup")

    st.info(
        "Welcome! Create your first Admin account. "
        "This setup will appear only when the database has no users."
    )

    with st.form("admin_setup_form"):

        full_name = st.text_input("Admin Full Name")

        username = st.text_input(
            "Admin Username",
            placeholder="Example: campusadmin"
        )

        password = st.text_input(
            "Create Password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Create Admin Account",
            use_container_width=True
        )

        if submitted:

            if not full_name.strip() or not username.strip():
                st.error("Please enter your name and username.")

            elif len(password) < 8:
                st.error("Password must contain at least 8 characters.")

            elif password != confirm_password:
                st.error("Passwords do not match.")

            else:
                try:
                    create_user(
                        full_name=full_name,
                        username=username,
                        password=password,
                        role="Admin"
                    )

                    st.success(
                        "Admin account created successfully! "
                        "You can now log in."
                    )

                    st.rerun()

                except Exception as error:
                    st.error(f"Could not create account: {error}")


# --------------------------------------------------
# LOGIN PAGE
# --------------------------------------------------

def login_page():

    show_header()

    left, center, right = st.columns([1, 1.2, 1])

    with center:

        st.subheader("Login to your account")

        with st.form("login_form"):

            username = st.text_input("Username")

            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Login",
                use_container_width=True
            )

            if submitted:

                user = authenticate_user(username, password)

                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error(
                        "Invalid username or password, "
                        "or your account is inactive."
                    )


# --------------------------------------------------
# HOME PAGE AFTER LOGIN
# --------------------------------------------------

def home_page():

    user = st.session_state.user

    show_header()

    st.sidebar.title("Campus SkillTrack")

    st.sidebar.write(f"Welcome, **{user['full_name']}**")

    st.sidebar.write(f"Role: {user['role']}")

    st.sidebar.divider()

    if st.sidebar.button("Logout", use_container_width=True):
        st.session_state.user = None
        st.rerun()

    st.title(f"Welcome, {user['full_name']}")

    if user["role"] == "Admin":

        st.success("Administrator access")

        st.write(
            "You have access to all departments, staff, "
            "skills, students, assessments and reports."
        )

        st.subheader("Admin Workspace")

        col1, col2, col3 = st.columns(3)

        col1.metric("Departments", "0")
        col2.metric("Staff Members", "0")
        col3.metric("Skills", "0")

        st.info(
            "Department management and staff creation "
            "will be added in Phase 2."
        )

    elif user["role"] == "Staff":

        st.success("Staff access")

        st.write(
            "You will be able to manage your assigned skills, "
            "student lists, assessments and marks."
        )

        st.info(
            "Staff skill management will be enabled in the next phase."
        )

    elif user["role"] == "Management":

        st.success("Management access")

        st.write(
            "You will be able to view consolidated department "
            "performance and reports."
        )

        st.info(
            "Management dashboards will be enabled in a later phase."
        )


# --------------------------------------------------
# MAIN APPLICATION
# --------------------------------------------------

if user_count() == 0:
    first_admin_setup()

elif st.session_state.user is None:
    login_page()

else:
    home_page()
