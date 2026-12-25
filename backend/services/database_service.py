
import os
import sqlite3

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

DATABASE_PATH = os.path.join(
    BASE_DIR, "backend", "database", "cognitra.db"
)

UPLOAD_DIR = os.path.abspath(
    os.path.join(BASE_DIR, "backend", "uploaded_files")
)


def get_connection():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def create_database():
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                file_path TEXT NOT NULL
            )
        """)

        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(documents)"
            ).fetchall()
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

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL DEFAULT 'New Chat',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()

    finally:
        connection.close()


def save_document(filename, file_path, file_hash):
    create_database()
    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO documents
                (filename, file_path, file_hash, upload_date)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (filename, file_path, file_hash)
        )

        connection.commit()

    finally:
        connection.close()


def get_all_documents():
    create_database()
    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT id, filename, upload_date
            FROM documents
            ORDER BY upload_date DESC
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def get_document_by_id(document_id):
    create_database()
    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT id, filename, file_path, upload_date
            FROM documents
            WHERE id = ?
            """,
            (document_id,)
        ).fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


def get_document_by_hash(file_hash):
    create_database()
    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT *
            FROM documents
            WHERE file_hash = ?
            LIMIT 1
            """,
            (file_hash,)
        ).fetchone()

        return dict(row) if row else None

    finally:
        connection.close()


def delete_document(document_id):
    """
    Permanently delete a document's database records
    and its original PDF from the uploaded_files folder.
    """

    create_database()
    connection = get_connection()

    file_path = None

    try:
        row = connection.execute(
            """
            SELECT filename, file_path
            FROM documents
            WHERE id = ?
            """,
            (document_id,)
        ).fetchone()

        if not row:
            return False

        filename = row["filename"]
        file_path = row["file_path"]

        # Delete document chunks if the table exists.
        table_exists = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'document_chunks'
            """
        ).fetchone()

        if table_exists:
            connection.execute(
                """
                DELETE FROM document_chunks
                WHERE document_name = ?
                """,
                (filename,)
            )

        # Delete document metadata.
        connection.execute(
            "DELETE FROM documents WHERE id = ?",
            (document_id,)
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    # Delete the original PDF only if it is inside uploaded_files.
    if file_path:
        absolute_file_path = os.path.abspath(file_path)

        try:
            if (
                os.path.commonpath(
                    [UPLOAD_DIR, absolute_file_path]
                ) == UPLOAD_DIR
                and os.path.isfile(absolute_file_path)
            ):
                os.remove(absolute_file_path)

        except OSError:
            # Database records are deleted, but the file
            # could not be removed from disk.
            raise

    return True


# ---------------- CHAT HISTORY FUNCTIONS ----------------

def create_conversation(title="New Chat"):
    create_database()
    connection = get_connection()

    try:
        cursor = connection.execute(
            "INSERT INTO conversations (title) VALUES (?)",
            (title,)
        )

        conversation_id = cursor.lastrowid
        connection.commit()

        return conversation_id

    finally:
        connection.close()


def save_message(conversation_id, role, content):
    if role not in ("user", "assistant"):
        raise ValueError("Invalid message role")

    create_database()
    connection = get_connection()

    try:
        conversation = connection.execute(
            "SELECT id FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()

        if not conversation:
            raise ValueError("Conversation not found")

        connection.execute(
            """
            INSERT INTO messages
                (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            (conversation_id, role, content)
        )

        connection.execute(
            """
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (conversation_id,)
        )

        if role == "user":
            connection.execute(
                """
                UPDATE conversations
                SET title = CASE
                    WHEN title = 'New Chat' THEN ?
                    ELSE title
                END
                WHERE id = ?
                """,
                (content[:60], conversation_id)
            )

        connection.commit()

    finally:
        connection.close()


def get_all_conversations():
    create_database()
    connection = get_connection()

    try:
        rows = connection.execute("""
            SELECT id, title, created_at, updated_at
            FROM conversations
            ORDER BY updated_at DESC
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def get_conversation_messages(conversation_id):
    create_database()
    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT id, conversation_id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,)
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


def delete_conversation(conversation_id):
    create_database()
    connection = get_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,)
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()
