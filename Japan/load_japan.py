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

japan_dir = "/home/pquigley/law_library/Japan"

for filename in os.listdir(japan_dir):
    if not filename.endswith(".txt"):
        continue

    filepath = os.path.join(japan_dir, filename)
    print(f"Loading: {filename}")

    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    cur.execute("""
        INSERT INTO statutes (state, volume, content, source_file, last_updated)
        VALUES (%s, %s, %s, %s, %s)
    """, ("Japan", filename.replace(".txt",""), content, filename, date.today()))

conn.commit()

# Update search vectors for Japan entries
cur.execute("""
    UPDATE statutes SET search_vector = to_tsvector('english', content)
    WHERE state = 'Japan' AND search_vector IS NULL
""")
conn.commit()
cur.close()
conn.close()
print("Done! Japan laws loaded.")
