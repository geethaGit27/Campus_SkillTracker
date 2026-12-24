
import sqlite3
import hashlib
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "campus_skilltrack.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# PASSWORD SECURITY

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        310000
    ).hex()

    return f"{salt}${password_hash}"


def verify_password(password, stored_hash):
    try:
        salt, saved_hash = stored_hash.split("$", 1)
        entered_hash = hash_password(password, salt)
        return secrets.compare_digest(
            entered_hash.split("$", 1)[1],
            saved_hash
        )
    except (ValueError, AttributeError):
        return False


# DATABASE INITIALIZATION

def initialize_database():
    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK(role IN ('Admin','Staff','Management')),
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                department_name TEXT NOT NULL UNIQUE,
                department_code TEXT,
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS staff_departments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                department_id INTEGER NOT NULL,
                UNIQUE(user_id, department_id),
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(department_id) REFERENCES departments(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                department_id INTEGER NOT NULL,
                skill_name TEXT NOT NULL,
                semester TEXT,
                academic_year TEXT,
                mentor_id INTEGER,
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(department_id) REFERENCES departments(id),
                FOREIGN KEY(mentor_id) REFERENCES users(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                department_id INTEGER NOT NULL,
                batch TEXT NOT NULL,
                register_number TEXT NOT NULL,
                student_name TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(department_id, batch, register_number),
                FOREIGN KEY(department_id) REFERENCES departments(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                skill_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                unit TEXT,
                week_number INTEGER,
                assessment_date TEXT,
                assessment_type TEXT DEFAULT 'Marks',
                max_marks REAL,
                created_by INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(skill_id) REFERENCES skills(id),
                FOREIGN KEY(created_by) REFERENCES users(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS rubric_criteria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assessment_id INTEGER NOT NULL,
                criterion_name TEXT NOT NULL,
                max_score REAL DEFAULT 5,
                sequence_number INTEGER DEFAULT 1,
                FOREIGN KEY(assessment_id) REFERENCES assessments(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS assessment_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assessment_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                status TEXT DEFAULT 'Pending',
                total_marks REAL,
                level TEXT,
                remarks TEXT,
                updated_by INTEGER,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(assessment_id, student_id),
                FOREIGN KEY(assessment_id) REFERENCES assessments(id),
                FOREIGN KEY(student_id) REFERENCES students(id),
                FOREIGN KEY(updated_by) REFERENCES users(id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS criterion_scores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                result_id INTEGER NOT NULL,
                criterion_id INTEGER NOT NULL,
                score REAL,
                UNIQUE(result_id, criterion_id),
                FOREIGN KEY(result_id) REFERENCES assessment_results(id),
                FOREIGN KEY(criterion_id) REFERENCES rubric_criteria(id)
            )
        """)

        conn.commit()


# USER MANAGEMENT

def user_count():
    with get_connection() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]


def create_user(full_name, username, password, role):
    full_name = full_name.strip()
    username = username.strip().lower()

    if not full_name or not username or not password:
        raise ValueError("All fields are required.")

    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")

    if role not in ("Admin", "Staff", "Management"):
        raise ValueError("Invalid role.")

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO users
            (full_name, username, password_hash, role)
            VALUES (?, ?, ?, ?)
        """, (
            full_name,
            username,
            hash_password(password),
            role
        ))


def authenticate_user(username, password):
    with get_connection() as conn:
        user = conn.execute("""
            SELECT *
            FROM users
            WHERE username = ?
            AND is_active = 1
        """, (username.strip().lower(),)).fetchone()

    if user and verify_password(password, user["password_hash"]):
        return dict(user)

    return None


def get_all_users():
    with get_connection() as conn:
        return conn.execute("""
            SELECT id, full_name, username, role, is_active, created_at
            FROM users
            ORDER BY full_name
        """).fetchall()


# DEPARTMENT MANAGEMENT

def add_department(department_name, department_code=""):
    department_name = department_name.strip()

    if not department_name:
        raise ValueError("Department name is required.")

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO departments
            (department_name, department_code)
            VALUES (?, ?)
        """, (department_name, department_code.strip().upper()))


def update_department(department_id, department_name, department_code=""):
    with get_connection() as conn:
        conn.execute("""
            UPDATE departments
            SET department_name=?, department_code=?
            WHERE id=?
        """, (
            department_name.strip(),
            department_code.strip().upper(),
            department_id
        ))


def deactivate_department(department_id):
    with get_connection() as conn:
        conn.execute("""
            UPDATE departments SET is_active=0 WHERE id=?
        """, (department_id,))


def get_all_departments():
    with get_connection() as conn:
        return conn.execute("""
            SELECT * FROM departments ORDER BY department_name
        """).fetchall()


def get_departments():
    with get_connection() as conn:
        return conn.execute("""
            SELECT * FROM departments
            WHERE is_active=1
            ORDER BY department_name
        """).fetchall()


# STAFF MANAGEMENT

def get_staff_users():
    with get_connection() as conn:
        return conn.execute("""
            SELECT id, full_name, username, role, is_active
            FROM users
            WHERE role='Staff'
            ORDER BY full_name
        """).fetchall()


def get_user_department_ids(user_id):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT department_id FROM staff_departments
            WHERE user_id=?
        """, (user_id,)).fetchall()

    return [row["department_id"] for row in rows]


def assign_staff_departments(user_id, department_ids):
    department_ids = list(set(department_ids))

    with get_connection() as conn:
        user = conn.execute("""
            SELECT id, role FROM users WHERE id=?
        """, (user_id,)).fetchone()

        if not user or user["role"] != "Staff":
            raise ValueError("Selected user is not a staff account.")

        for department_id in department_ids:
            department = conn.execute("""
                SELECT id FROM departments
                WHERE id=? AND is_active=1
            """, (department_id,)).fetchone()

            if not department:
                raise ValueError("Invalid or inactive department.")

        conn.execute("""
            DELETE FROM staff_departments WHERE user_id=?
        """, (user_id,))

        for department_id in department_ids:
            conn.execute("""
                INSERT INTO staff_departments
                (user_id, department_id)
                VALUES (?, ?)
            """, (user_id, department_id))


def get_staff_department_details():
    with get_connection() as conn:
        return conn.execute("""
            SELECT
                u.id AS staff_id,
                u.full_name,
                u.username,
                u.is_active,
                d.department_name
            FROM users u
            LEFT JOIN staff_departments sd ON u.id=sd.user_id
            LEFT JOIN departments d ON sd.department_id=d.id
            WHERE u.role='Staff'
            ORDER BY u.full_name, d.department_name
        """).fetchall()


def set_user_active_status(user_id, is_active):
    with get_connection() as conn:
        conn.execute("""
            UPDATE users SET is_active=? WHERE id=?
        """, (1 if is_active else 0, user_id))



# ==================================================
# PHASE 3 - SKILL MANAGEMENT DATABASE FUNCTIONS
# ==================================================

def initialize_skill_tables():
    """Create the skills table without affecting existing data."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_id INTEGER NOT NULL,
            skill_name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            academic_year TEXT,
            batch TEXT,
            semester TEXT,
            sessions_per_week INTEGER DEFAULT 1,
            mentor_id INTEGER,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (department_id) REFERENCES departments(id),
            FOREIGN KEY (mentor_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


def add_skill(
    department_id,
    skill_name,
    category,
    description,
    academic_year,
    batch,
    semester,
    sessions_per_week,
    mentor_id
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO skills (
            department_id,
            skill_name,
            category,
            description,
            academic_year,
            batch,
            semester,
            sessions_per_week,
            mentor_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        department_id,
        skill_name,
        category,
        description,
        academic_year,
        batch,
        semester,
        sessions_per_week,
        mentor_id
    ))

    conn.commit()
    conn.close()


def get_all_skills():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            s.*,
            d.department_name,
            u.full_name AS mentor_name
        FROM skills s
        LEFT JOIN departments d
            ON s.department_id = d.id
        LEFT JOIN users u
            ON s.mentor_id = u.id
        ORDER BY d.department_name, s.skill_name
    """)

    rows = cursor.fetchall()
    conn.close()

    return rows


def update_skill_status(skill_id, is_active):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE skills
        SET is_active = ?
        WHERE id = ?
    """, (1 if is_active else 0, skill_id))

    conn.commit()
    conn.close()



def upgrade_skills_table():
    """Safely add missing columns to the existing skills table."""

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("PRAGMA table_info(skills)")
    existing_columns = {
        row[1] for row in cursor.fetchall()
    }

    required_columns = {
        "category": "TEXT DEFAULT 'Technical'",
        "description": "TEXT",
        "academic_year": "TEXT",
        "batch": "TEXT",
        "semester": "TEXT",
        "sessions_per_week": "INTEGER DEFAULT 1",
        "mentor_id": "INTEGER",
        "is_active": "INTEGER DEFAULT 1",
        "created_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
    }

    for column, definition in required_columns.items():
        if column not in existing_columns:
            cursor.execute(
                f"ALTER TABLE skills ADD COLUMN {column} {definition}"
            )

    conn.commit()
    conn.close()



# ==================================================
# PHASE 4 - STUDENT MANAGEMENT
# ==================================================

def upgrade_student_table():
    """Safely add year and section columns to existing students table."""

    with get_connection() as conn:
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(students)").fetchall()
        }

        if "academic_year" not in columns:
            conn.execute(
                "ALTER TABLE students ADD COLUMN academic_year TEXT"
            )

        if "section" not in columns:
            conn.execute(
                "ALTER TABLE students ADD COLUMN section TEXT"
            )


def add_or_update_student(
    department_id,
    batch,
    register_number,
    student_name,
    academic_year="",
    section=""
):
    """Add a student or update their details using the unique student key."""

    register_number = str(register_number).strip()
    student_name = str(student_name).strip()

    if not register_number or not student_name:
        raise ValueError("Register number and student name are required.")

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO students (
                department_id,
                batch,
                register_number,
                student_name,
                academic_year,
                section,
                is_active
            )
            VALUES (?, ?, ?, ?, ?, ?, 1)

            ON CONFLICT(department_id, batch, register_number)
            DO UPDATE SET
                student_name = excluded.student_name,
                academic_year = excluded.academic_year,
                section = excluded.section,
                is_active = 1
        """, (
            department_id,
            batch,
            register_number,
            student_name,
            academic_year,
            section
        ))


def get_students(department_id=None, batch=None):
    """Retrieve active students with optional department and batch filters."""

    query = """
        SELECT
            s.*,
            d.department_name
        FROM students s
        JOIN departments d ON s.department_id = d.id
        WHERE s.is_active = 1
    """

    params = []

    if department_id is not None:
        query += " AND s.department_id = ?"
        params.append(department_id)

    if batch:
        query += " AND s.batch = ?"
        params.append(batch)

    query += " ORDER BY s.register_number"

    with get_connection() as conn:
        return conn.execute(query, params).fetchall()


def get_student_count():
    with get_connection() as conn:
        return conn.execute("""
            SELECT COUNT(*) FROM students WHERE is_active = 1
        """).fetchone()[0]


def set_skill_active_status(skill_id, is_active):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE skills
        SET is_active = ?
        WHERE id = ?
        """,
        (int(is_active), skill_id)
    )

    conn.commit()
    conn.close()


# ==================================================
# PHASE 4 - TASKS AND BULK MARKS
# ==================================================

def create_assessment(
    skill_id,
    title,
    week_number,
    assessment_date,
    max_marks,
    created_by
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO assessments (
                skill_id,
                title,
                week_number,
                assessment_date,
                assessment_type,
                max_marks,
                created_by
            )
            VALUES (?, ?, ?, ?, 'Marks', ?, ?)
        """, (
            skill_id,
            title.strip(),
            week_number,
            assessment_date,
            max_marks,
            created_by
        ))


def get_assessments_for_skill(skill_id):
    with get_connection() as conn:
        return conn.execute("""
            SELECT *
            FROM assessments
            WHERE skill_id = ?
            ORDER BY week_number, id
        """, (skill_id,)).fetchall()


def get_assessment_results(assessment_id):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT *
            FROM assessment_results
            WHERE assessment_id = ?
        """, (assessment_id,)).fetchall()

    return {
        row["student_id"]: dict(row)
        for row in rows
    }


def save_assessment_results(
    assessment_id,
    student_records,
    updated_by
):
    """
    Insert or update marks for a selected assessment.
    Existing records are updated, not duplicated.
    """

    with get_connection() as conn:
        for record in student_records:

            conn.execute("""
                INSERT INTO assessment_results (
                    assessment_id,
                    student_id,
                    status,
                    total_marks,
                    remarks,
                    updated_by,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)

                ON CONFLICT(assessment_id, student_id)
                DO UPDATE SET
                    status = excluded.status,
                    total_marks = excluded.total_marks,
                    remarks = excluded.remarks,
                    updated_by = excluded.updated_by,
                    updated_at = CURRENT_TIMESTAMP
            """, (
                assessment_id,
                record["student_id"],
                record["status"],
                record["total_marks"],
                record["remarks"],
                updated_by
            ))
