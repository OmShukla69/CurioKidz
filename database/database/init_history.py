import sqlite3

conn = sqlite3.connect("curiokidz.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    question TEXT,
    answer TEXT,
    asked_at TEXT
)
""")

conn.commit()
conn.close()
print("History table created successfully!")
