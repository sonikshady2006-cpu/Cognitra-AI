
import re
import hashlib
import math

DIMENSIONS = 512


def tokenize(text):
    return re.findall(r"\b[a-zA-Z0-9]+\b", text.lower())


def create_embedding(text):
    words = tokenize(text)

    vector = [0.0] * DIMENSIONS

    for word in words:
        index = int(
            hashlib.sha256(word.encode()).hexdigest(), 16
        ) % DIMENSIONS

        vector[index] += 1.0

    magnitude = math.sqrt(
        sum(value * value for value in vector)
    )

    if magnitude > 0:
        vector = [value / magnitude for value in vector]

    return vector


def generate_embeddings(texts):
    return [create_embedding(text) for text in texts]


def generate_query_embedding(query):
    return create_embedding(query)
