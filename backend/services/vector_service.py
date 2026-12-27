
import json
import re
import math

from services.database_service import get_connection
from services.embedding_service import (
    create_embedding,
    cosine_similarity
)


# --------------------------------------------------
# CREATE VECTOR TABLE
# --------------------------------------------------

def create_vector_table():
    """
    Ensure that the document_chunks table exists.
    The database table is initialized by database_service.py.
    """

    connection = get_connection()
    cursor = connection.cursor()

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

    connection.commit()
    connection.close()


# --------------------------------------------------
# STORE DOCUMENT CHUNKS
# --------------------------------------------------

def store_chunks(chunks, document_name, page_number, user_id):
    """
    Store text chunks and their embeddings in SQLite.

    Args:
        chunks: List of extracted text chunks.
        document_name: Name of the uploaded PDF.
        page_number: PDF page number.
        user_id: ID of the logged-in user.
    """

    if not user_id:
        raise ValueError("user_id is required.")

    if not chunks:
        return 0

    connection = get_connection()
    cursor = connection.cursor()

    stored_count = 0

    try:
        for chunk in chunks:

            if not chunk or not chunk.strip():
                continue

            embedding = create_embedding(chunk)

            cursor.execute("""
                INSERT INTO document_chunks
                (document_name, chunk_text, embedding, user_id, page_number)
                VALUES (?, ?, ?, ?, ?)
            """, (
                document_name,
                chunk,
                json.dumps(embedding),
                user_id,
                page_number
            ))

            stored_count += 1

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    return stored_count


# --------------------------------------------------
# TOKENIZE TEXT
# --------------------------------------------------

def tokenize(text):
    """Convert text into lowercase words."""

    if not text:
        return set()

    return set(
        re.findall(r"\b[a-z0-9]+\b", text.lower())
    )


# --------------------------------------------------
# CALCULATE KEYWORD SIMILARITY
# --------------------------------------------------

def keyword_similarity(query, chunk_text):
    """Calculate simple keyword overlap."""

    query_words = tokenize(query)
    chunk_words = tokenize(chunk_text)

    if not query_words or not chunk_words:
        return 0.0

    common_words = query_words.intersection(chunk_words)

    return len(common_words) / len(query_words)


# --------------------------------------------------
# SEARCH DOCUMENT CHUNKS
# --------------------------------------------------

def search_chunks(query, user_id, limit=5):
    """
    Search relevant PDF chunks belonging to one user.

    Returns a list of dictionaries containing:
        document_name
        chunk_text
        page_number
        score
    """

    if not user_id:
        raise ValueError("user_id is required.")

    if not query or not query.strip():
        return []

    query_embedding = create_embedding(query)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            id,
            document_name,
            chunk_text,
            embedding,
            page_number
        FROM document_chunks
        WHERE user_id = ?
    """, (user_id,))

    rows = cursor.fetchall()
    connection.close()

    results = []

    for row in rows:

        try:
            stored_embedding = json.loads(row["embedding"])

            vector_score = cosine_similarity(
                query_embedding,
                stored_embedding
            )

            keyword_score = keyword_similarity(
                query,
                row["chunk_text"]
            )

            # Combine vector and keyword scores.
            final_score = (
                0.7 * vector_score +
                0.3 * keyword_score
            )

            results.append({
                "id": row["id"],
                "document_name": row["document_name"],
                "chunk_text": row["chunk_text"],
                "page_number": row["page_number"],
                "score": final_score
            })

        except (ValueError, TypeError, json.JSONDecodeError):
            continue

    # Return the most relevant chunks first.
    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:max(1, limit)]


# --------------------------------------------------
# DELETE CHUNKS FOR A DOCUMENT
# --------------------------------------------------

def delete_document_chunks(document_name, user_id):
    """Delete all chunks for a user's document."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM document_chunks
        WHERE document_name = ? AND user_id = ?
    """, (document_name, user_id))

    deleted_count = cursor.rowcount

    connection.commit()
    connection.close()

    return deleted_count


# --------------------------------------------------
# DELETE ALL USER CHUNKS
# --------------------------------------------------

def delete_all_user_chunks(user_id):
    """Delete all stored chunks belonging to a user."""

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        DELETE FROM document_chunks
        WHERE user_id = ?
    """, (user_id,))

    deleted_count = cursor.rowcount

    connection.commit()
    connection.close()

    return deleted_count


# --------------------------------------------------
# INITIALIZE VECTOR TABLE
# --------------------------------------------------

create_vector_table()
