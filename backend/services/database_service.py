
import os
import sqlite3

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

DATABASE_PATH = os.path.join(
    BASE_DIR, "backend", "database", "cognitra.db"
)


def create_database():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL
        )
    """)

    columns = [
        row[1] for row in
        connection.execute("PRAGMA table_info(documents)").fetchall()
    ]

    if "upload_date" not in columns:
        connection.execute(
            "ALTER TABLE documents ADD COLUMN upload_date TIMESTAMP"
        )

    if "file_hash" not in columns:
        connection.execute(
            "ALTER TABLE documents ADD COLUMN file_hash TEXT"
        )

    connection.execute("""
        UPDATE documents
        SET upload_date = CURRENT_TIMESTAMP
        WHERE upload_date IS NULL
    """)

    connection.commit()
    connection.close()


def save_document(filename, file_path, file_hash):
    create_database()

    connection = sqlite3.connect(DATABASE_PATH)

    connection.execute(
        """
        INSERT INTO documents (filename, file_path, file_hash, upload_date)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """,
        (filename, file_path, file_hash)
    )

    connection.commit()
    connection.close()


def get_all_documents():
    create_database()

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    rows = connection.execute("""
        SELECT id, filename, upload_date
        FROM documents
        ORDER BY upload_date DESC
    """).fetchall()

    documents = [dict(row) for row in rows]

    connection.close()

    return documents


def get_document_by_hash(file_hash):
    create_database()

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    row = connection.execute(
        "SELECT * FROM documents WHERE file_hash = ? LIMIT 1",
        (file_hash,)
    ).fetchone()

    connection.close()

    return dict(row) if row else None





def delete_document(document_id):
    create_database()

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        row = connection.execute(
            "SELECT filename, file_path FROM documents WHERE id = ?",
            (document_id,)
        ).fetchone()

        if not row:
            return False

        filename = row["filename"]
        file_path = row["file_path"]

        # Check whether document_chunks table exists
        table_exists = connection.execute("""
            SELECT name FROM sqlite_master
            WHERE type = 'table' AND name = 'document_chunks'
        """).fetchone()

        # Delete associated chunks
        if table_exists:
            connection.execute(
                "DELETE FROM document_chunks WHERE document_name = ?",
                (filename,)
            )

        # Delete document record
        connection.execute(
            "DELETE FROM documents WHERE id = ?",
            (document_id,)
        )

        connection.commit()

        # Delete the actual PDF file
        upload_dir = os.path.abspath(
            os.path.join(BASE_DIR, "backend", "uploaded_files")
        )
        file_path = os.path.abspath(file_path)

        if os.path.commonpath([upload_dir, file_path]) == upload_dir:
            if os.path.isfile(file_path):
                os.remove(file_path)

        return True

    finally:
        connection.close()
