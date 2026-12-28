import sqlite3
import os
from pathlib import Path
from datetime import datetime, timezone


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATABASE_DIR / "cognitra.db"

LEGACY_OWNER_EMAIL = "cognitratest26@gmail.com"


def get_connection():
    """Create and return a database connection."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def current_time():
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------
# CREATE DATABASE TABLES
# --------------------------------------------------

def initialize_database():
    """Create all required tables if they do not exist."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token TEXT NOT NULL UNIQUE,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
                ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            file_hash TEXT NOT NULL,
            user_id INTEGER NOT NULL,
            uploaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
                ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT DEFAULT 'New Chat',
            user_id INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
                ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
                ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id)
                ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS document_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_name TEXT NOT NULL,
            chunk_text TEXT NOT NULL,
            embedding TEXT,
            user_id INTEGER,
            page_number INTEGER DEFAULT 1
        )
    """)

    # Add missing columns to older database versions.
    cursor.execute("PRAGMA table_info(document_chunks)")
    chunk_columns = [row["name"] for row in cursor.fetchall()]

    if "user_id" not in chunk_columns:
        cursor.execute(
            "ALTER TABLE document_chunks ADD COLUMN user_id INTEGER"
        )

    if "page_number" not in chunk_columns:
        cursor.execute(
            "ALTER TABLE document_chunks ADD COLUMN page_number INTEGER DEFAULT 1"
        )

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_documents_user
        ON documents(user_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_conversations_user
        ON conversations(user_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_messages_conversation
        ON messages(conversation_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_chunks_user
        ON document_chunks(user_id)
    """)

    connection.commit()
    connection.close()


# --------------------------------------------------
# USER REGISTRATION AND LOGIN
# --------------------------------------------------

def register_user(name, email, password_hash):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO users (name, email, password_hash)
            VALUES (?, ?, ?)
        """, (name, email.lower().strip(), password_hash))

        connection.commit()
        return cursor.lastrowid

    except sqlite3.IntegrityError:
        return None

    finally:
        connection.close()


def get_user_by_email(email):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        SELECT * FROM users
        WHERE email = ?
    """, (email.lower().strip(),))

    user = cursor.fetchone()
    connection.close()

    return dict(user) if user else None


def get_user_by_id(user_id):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        SELECT id, name, email, created_at
        FROM users
        WHERE id = ?
    """, (user_id,))

    user = cursor.fetchone()
    connection.close()

    return dict(user) if user else None


# --------------------------------------------------
# USER SESSIONS
# --------------------------------------------------

def save_user_session(user_id, token):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO user_sessions (user_id, token)
        VALUES (?, ?)
    """, (user_id, token))

    connection.commit()
    connection.close()

    return True


def get_user_by_token(token):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        SELECT users.*
        FROM users
        INNER JOIN user_sessions
        ON users.id = user_sessions.user_id
        WHERE user_sessions.token = ?
    """, (token,))

    user = cursor.fetchone()
    connection.close()

    return dict(user) if user else None


def delete_user_session(token):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        DELETE FROM user_sessions
        WHERE token = ?
    """, (token,))

    connection.commit()
    connection.close()

    return True


# --------------------------------------------------
# DOCUMENT MANAGEMENT
# --------------------------------------------------

def save_document(filename, file_path, file_hash, user_id):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO documents
        (filename, file_path, file_hash, user_id)
        VALUES (?, ?, ?, ?)
    """, (filename, file_path, file_hash, user_id))

    connection.commit()
    document_id = cursor.lastrowid
    connection.close()

    return document_id


def get_all_documents(user_id):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        SELECT *
        FROM documents
        WHERE user_id = ?
        ORDER BY uploaded_at DESC
    """, (user_id,))

    documents = [dict(row) for row in cursor.fetchall()]
    connection.close()

    return documents


def get_document_by_id(document_id, user_id):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        SELECT *
        FROM documents
        WHERE id = ? AND user_id = ?
    """, (document_id, user_id))

    document = cursor.fetchone()
    connection.close()

    return dict(document) if document else None


def get_document_by_hash(file_hash, user_id):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        SELECT *
        FROM documents
        WHERE file_hash = ? AND user_id = ?
    """, (file_hash, user_id))

    document = cursor.fetchone()
    connection.close()

    return dict(document) if document else None


def delete_document(document_id, user_id):
    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM document_chunks
        WHERE document_name IN (
            SELECT filename
            FROM documents
            WHERE id = ? AND user_id = ?
        )
        AND user_id = ?
    """, (document_id, user_id, user_id))

    cursor.execute("""
        DELETE FROM documents
        WHERE id = ? AND user_id = ?
    """, (document_id, user_id))

    deleted = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return deleted


# --------------------------------------------------
# CONVERSATION MANAGEMENT
# --------------------------------------------------

def create_conversation(title="New Chat", user_id=None):
    if user_id is None:
        raise ValueError("user_id is required")

    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO conversations (title, user_id)
        VALUES (?, ?)
    """, (title, user_id))

    connection.commit()
    conversation_id = cursor.lastrowid
    connection.close()

    return conversation_id


def get_all_conversations(user_id):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        SELECT *
        FROM conversations
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (user_id,))

    conversations = [dict(row) for row in cursor.fetchall()]
    connection.close()

    return conversations


def get_conversation_by_id(conversation_id, user_id):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        SELECT *
        FROM conversations
        WHERE id = ? AND user_id = ?
    """, (conversation_id, user_id))

    conversation = cursor.fetchone()
    connection.close()

    return dict(conversation) if conversation else None



def save_message(conversation_id, role, content, user_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Verify that this conversation belongs to the user.
        cursor.execute(
            """
            SELECT id
            FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        )

        if not cursor.fetchone():
            raise ValueError("Conversation not found")

        # The existing messages table has no user_id column.
        cursor.execute(
            """
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            (conversation_id, role, content)
        )

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()


def get_conversation_messages(conversation_id, user_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Verify conversation ownership first.
        cursor.execute(
            """
            SELECT id
            FROM conversations
            WHERE id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        )

        if not cursor.fetchone():
            return []

        cursor.execute(
            """
            SELECT *
            FROM messages
            WHERE conversation_id = ?
            ORDER BY created_at ASC, id ASC
            """,
            (conversation_id,)
        )

        messages = [dict(row) for row in cursor.fetchall()]
        return messages

    finally:
        connection.close()



def delete_conversation(conversation_id, user_id):
    connection = get_connection()

    cursor = connection.cursor()
    cursor.execute("""
        DELETE FROM conversations
        WHERE id = ? AND user_id = ?
    """, (conversation_id, user_id))

    deleted = cursor.rowcount > 0

    connection.commit()
    connection.close()

    return deleted


# --------------------------------------------------
# INITIALIZE DATABASE
# --------------------------------------------------

initialize_database()