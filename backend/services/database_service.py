import sqlite3
import os

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

DATABASE_PATH = os.path.join(
    BASE_DIR, "backend", "database", "cognitra.db"
)

os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)


def save_document(filename, file_path):
    connection = sqlite3.connect(DATABASE_PATH)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.execute(
        "INSERT INTO documents (filename, file_path) VALUES (?, ?)",
        (filename, file_path)
    )

    connection.commit()
    connection.close()
    