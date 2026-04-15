import os
import psycopg2
from datetime import date

conn = psycopg2.connect(
    dbname="law_library",
    user="lawuser",
    password="lawpass123",
    host="localhost"
)
cur = conn.cursor()

archive_dir = "/home/pquigley/law_library/USA/Georgia/ocga_archive/gov.ga.ocga.2024"

for filename in os.listdir(archive_dir):
    if not filename.endswith(".txt"):
        continue

    filepath = os.path.join(archive_dir, filename)
    print(f"Loading: {filename}")

    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    cur.execute("""
        INSERT INTO statutes (state, volume, content, source_file, last_updated)
        VALUES (%s, %s, %s, %s, %s)
    """, ("Georgia", filename, content, filename, date.today()))

conn.commit()
cur.close()
conn.close()
print("Done! All files loaded.")
