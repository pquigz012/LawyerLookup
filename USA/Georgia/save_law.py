import os
import sqlite3

def save_law(state, title, chapter, section, text, url):
    # Build folder path (relative to current directory)
    base_path = f"Title_{str(title).zfill(2)}/Chapter_{str(chapter).zfill(2)}"
    os.makedirs(base_path, exist_ok=True)

    # File name
    file_name = f"{section}.txt"
    file_path = os.path.join(base_path, file_name)

    # Save file
    with open(file_path, "w") as f:
        f.write(text)

    # Save to DB
    conn = sqlite3.connect("law.db")
    c = conn.cursor()

    c.execute("""
    INSERT INTO laws (
        country, state, title, chapter, section,
        file_path, raw_text, source_url
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ("USA", state, title, chapter, section, file_path, text, url))

    conn.commit()
    conn.close()

    print(f"Saved {section}")
