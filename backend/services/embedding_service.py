
import re
import hashlib
import math


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DIMENSIONS = 512


# --------------------------------------------------
# TEXT PREPROCESSING
# --------------------------------------------------

def preprocess_text(text):
    """Clean and tokenize the input text."""

    if not text:
        return []

    text = text.lower()

    words = re.findall(r"\b[a-z0-9]+\b", text)

    return words


# --------------------------------------------------
# CREATE SINGLE TEXT EMBEDDING
# --------------------------------------------------

def create_embedding(text):
    """
    Convert text into a 512-dimensional numerical vector
    using a deterministic hashing technique.
    """

    vector = [0.0] * DIMENSIONS

    words = preprocess_text(text)

    if not words:
        return vector

    for word in words:

        # Generate a stable hash for each word.
        hash_value = hashlib.sha256(
            word.encode("utf-8")
        ).hexdigest()

        index = int(hash_value, 16) % DIMENSIONS

        vector[index] += 1.0

    # Normalize the vector.
    magnitude = math.sqrt(
        sum(value * value for value in vector)
    )

    if magnitude > 0:
        vector = [
            value / magnitude
            for value in vector
        ]

    return vector


# --------------------------------------------------
# GENERATE MULTIPLE EMBEDDINGS
# --------------------------------------------------

def generate_embeddings(texts):
    """
    Generate embeddings for multiple text chunks.
    """

    return [
        create_embedding(text)
        for text in texts
    ]


# --------------------------------------------------
# GENERATE QUERY EMBEDDING
# --------------------------------------------------

def generate_query_embedding(query):
    """
    Generate an embedding for a user's question.
    """

    return create_embedding(query)


# --------------------------------------------------
# COSINE SIMILARITY
# --------------------------------------------------

def cosine_similarity(vector1, vector2):
    """Calculate cosine similarity between two vectors."""

    if not vector1 or not vector2:
        return 0.0

    if len(vector1) != len(vector2):
        raise ValueError("Embedding dimensions do not match.")

    dot_product = sum(
        a * b for a, b in zip(vector1, vector2)
    )

    magnitude1 = math.sqrt(
        sum(a * a for a in vector1)
    )

    magnitude2 = math.sqrt(
        sum(b * b for b in vector2)
    )

    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0

    return dot_product / (magnitude1 * magnitude2)
