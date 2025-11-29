import sqlite3

conn = sqlite3.connect("curiokidz.db")
cursor = conn.cursor()

# Add streak_days column if it doesn't exist
try:
    cursor.execute("ALTER TABLE users ADD COLUMN streak_days INTEGER DEFAULT 0")
except sqlite3.OperationalError:
    print("streak_days column already exists")

# Add last_active column (stores date as TEXT: 'YYYY-MM-DD')
try:
    cursor.execute("ALTER TABLE users ADD COLUMN last_active TEXT")
except sqlite3.OperationalError:
    print("last_active column already exists")

conn.commit()
conn.close()
print("Streak columns added/verified successfully!")
