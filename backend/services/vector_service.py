
import sqlite3
import json
import os
import numpy as np

from services.embedding_service import (
    generate_embeddings,
    generate_query_embedding
)

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

DATABASE_PATH = os.path.join(
    BASE_DIR, "backend", "database", "cognitra.db"
)


def create_vector_table():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS document_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_name TEXT,
            page_number INTEGER,
            chunk_text TEXT,
            embedding TEXT
        )
    """)

    columns = [
        row[1] for row in
        connection.execute(
            "PRAGMA table_info(document_chunks)"
        ).fetchall()
    ]

    if "page_number" not in columns:
        connection.execute("""
            ALTER TABLE document_chunks
            ADD COLUMN page_number INTEGER
        """)

    connection.commit()
    connection.close()


def store_chunks(chunks, document_name, page_number):
    create_vector_table()

    embeddings = generate_embeddings(chunks)

    connection = sqlite3.connect(DATABASE_PATH)

    for chunk, embedding in zip(chunks, embeddings):
        connection.execute(
            """
            INSERT INTO document_chunks
            (document_name, page_number, chunk_text, embedding)
            VALUES (?, ?, ?, ?)
            """,
            (document_name, page_number, chunk, json.dumps(embedding))
        )

    connection.commit()
    connection.close()


def search_chunks(query, limit=3):
    create_vector_table()

    query_embedding = np.array(
        generate_query_embedding(query)
    )

    connection = sqlite3.connect(DATABASE_PATH)

    rows = connection.execute("""
        SELECT document_name, page_number, chunk_text, embedding
        FROM document_chunks
    """).fetchall()

    connection.close()

    results = []

    for name, page, text, stored_embedding in rows:
        embedding = np.array(json.loads(stored_embedding))

        denominator = (
            np.linalg.norm(query_embedding) *
            np.linalg.norm(embedding)
        )

        if denominator == 0:
            continue

        similarity = np.dot(
            query_embedding, embedding
        ) / denominator

        results.append({
            "document": name,
            "page": page,
            "text": text,
            "similarity": float(similarity)
        })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    return results[:limit]
