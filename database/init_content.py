import sqlite3

conn = sqlite3.connect("curiokidz.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS content (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT UNIQUE,
    explanation TEXT,
    example TEXT,
    videolink TEXT
)
""")

print("Content table created successfully!")

conn.commit()
conn.close()
