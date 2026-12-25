from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

print("Project folder:", BASE_DIR)
print("\nFiles and folders:")

for item in BASE_DIR.iterdir():
    print(item.name)

db_path = BASE_DIR / "data" / "campus_skilltrack.db"

print("\nDatabase path:", db_path)
print("Database exists:", db_path.exists())