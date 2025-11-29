import sqlite3

conn = sqlite3.connect("curiokidz.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS badges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    badge_name TEXT,
    UNIQUE(user_id, badge_name)
)
""")

print("Badges table created successfully!")
conn.commit()
conn.close()
