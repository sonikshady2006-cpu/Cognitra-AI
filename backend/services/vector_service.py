
import sqlite3
import json
import os
import re
import math
import numpy as np

from collections import Counter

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

STOP_WORDS = {
    "the", "is", "are", "was", "were", "a", "an",
    "and", "or", "of", "to", "in", "on", "for",
    "with", "what", "which", "who", "how", "why",
    "explain", "describe", "about", "from", "by",
    "it", "this", "that", "these", "those"
}


def tokenize(text):
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    return [word for word in words if word not in STOP_WORDS]


def create_vector_table():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    with sqlite3.connect(DATABASE_PATH) as connection:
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


def store_chunks(chunks, document_name, page_number):
    create_vector_table()

    embeddings = generate_embeddings(chunks)

    with sqlite3.connect(DATABASE_PATH) as connection:
        for chunk, embedding in zip(chunks, embeddings):
            connection.execute(
                """
                INSERT INTO document_chunks
                (document_name, page_number, chunk_text, embedding)
                VALUES (?, ?, ?, ?)
                """,
                (
                    document_name,
                    page_number,
                    chunk,
                    json.dumps(embedding)
                )
            )


def calculate_bm25(query_tokens, documents):
    total_docs = len(documents)

    if not total_docs:
        return []

    lengths = [len(tokens) for tokens in documents]
    average_length = sum(lengths) / max(total_docs, 1)

    document_frequency = Counter()

    for tokens in documents:
        document_frequency.update(set(tokens))

    scores = []

    for tokens in documents:
        frequencies = Counter(tokens)
        length = len(tokens)
        score = 0.0

        for term in set(query_tokens):
            frequency = frequencies[term]

            if frequency == 0:
                continue

            df = document_frequency[term]

            inverse_frequency = math.log(
                1 + (total_docs - df + 0.5) / (df + 0.5)
            )

            denominator = frequency + 1.5 * (
                1 - 0.75 + 0.75 * length /
                max(average_length, 1)
            )

            score += inverse_frequency * (
                frequency * 2.5
            ) / denominator

        scores.append(score)

    maximum = max(scores, default=0)

    if maximum > 0:
        scores = [score / maximum for score in scores]

    return scores


def search_chunks(query, limit=5):
    create_vector_table()

    query_tokens = tokenize(query)

    if not query_tokens:
        return []

    query_embedding = np.array(
        generate_query_embedding(query),
        dtype=float
    )

    with sqlite3.connect(DATABASE_PATH) as connection:
        rows = connection.execute("""
            SELECT document_name, page_number,
                   chunk_text, embedding
            FROM document_chunks
            WHERE chunk_text IS NOT NULL
        """).fetchall()

    if not rows:
        return []

    document_tokens = [
        tokenize(row[2]) for row in rows
    ]

    bm25_scores = calculate_bm25(
        query_tokens,
        document_tokens
    )

    results = []

    for index, row in enumerate(rows):
        name, page, text, stored_embedding = row

        try:
            embedding = np.array(
                json.loads(stored_embedding),
                dtype=float
            )

            if (
                embedding.shape != query_embedding.shape
                or not np.all(np.isfinite(embedding))
            ):
                continue

            denominator = (
                np.linalg.norm(query_embedding) *
                np.linalg.norm(embedding)
            )

            if denominator == 0:
                cosine_score = 0.0
            else:
                cosine_score = float(
                    np.dot(query_embedding, embedding) /
                    denominator
                )

            cosine_score = max(
                0.0, min(1.0, (cosine_score + 1) / 2)
            )

        except (ValueError, TypeError, json.JSONDecodeError):
            continue

        keyword_score = bm25_scores[index]

        final_score = (
            0.55 * cosine_score +
            0.45 * keyword_score
        )

        results.append({
            "document": name,
            "page": page,
            "text": text,
            "similarity": final_score
        })

    results.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    unique_results = []
    seen_chunks = set()

    for result in results:
        key = (
            result["document"],
            result["page"],
            result["text"].strip()
        )

        if key in seen_chunks:
            continue

        seen_chunks.add(key)
        unique_results.append(result)

        if len(unique_results) >= limit:
            break

    return unique_results
