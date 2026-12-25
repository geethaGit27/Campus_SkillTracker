
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

source = BASE_DIR / "data" / "campus_skilltrack.db"
backup_dir = BASE_DIR / "CampusSkillTrack_Backup"
backup_dir.mkdir(exist_ok=True)

destination = backup_dir / "campus_skilltrack_backup.db"

if not source.exists():
    raise FileNotFoundError(f"Database not found: {source}")

source_conn = sqlite3.connect(source)
backup_conn = sqlite3.connect(destination)

try:
    source_conn.backup(backup_conn)

    integrity = backup_conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]

    if integrity != "ok":
        raise RuntimeError(f"Backup integrity check failed: {integrity}")

    tables = backup_conn.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table'
        AND name NOT LIKE 'sqlite_%'
    """).fetchall()

    print("Backup created successfully!")
    print("Backup location:", destination)
    print("Integrity:", integrity)
    print("Tables copied:", len(tables))

finally:
    backup_conn.close()
    source_conn.close()
