
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "campus_skilltrack.db"

if not DB_PATH.exists():
    print("Database not found:", DB_PATH)
    raise SystemExit

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

print("\n========== DATABASE TABLES ==========\n")

cursor.execute("""
    SELECT name, sql
    FROM sqlite_master
    WHERE type = 'table'
    AND name NOT LIKE 'sqlite_%'
    ORDER BY name
""")

tables = cursor.fetchall()

for table_name, create_sql in tables:
    cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
    count = cursor.fetchone()[0]

    print(f"\nTABLE: {table_name}")
    print(f"RECORD COUNT: {count}")
    print("STRUCTURE:")
    print(create_sql)

    cursor.execute(f'PRAGMA table_info("{table_name}")')

    for column in cursor.fetchall():
        print(
            f"  {column[1]} | {column[2]} | "
            f"NOT NULL: {column[3]} | PRIMARY KEY: {column[5]}"
        )

conn.close()
print("\n========== INSPECTION COMPLETE ==========")
