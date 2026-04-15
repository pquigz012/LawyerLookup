import sqlite3

conn = sqlite3.connect("law.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS laws (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    country TEXT,
    state TEXT,
    title INTEGER,
    chapter INTEGER,
    section TEXT,
    file_path TEXT,
    raw_text TEXT,
    clean_text TEXT,
    source_url TEXT,
    last_updated TEXT
)
""")

conn.commit()
conn.close()

print("Database initialized.")
