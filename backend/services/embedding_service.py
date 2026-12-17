
import re
import hashlib
import math


def generate_embeddings(texts):
    return [create_embedding(text) for text in texts]


def generate_query_embedding(query):
    return create_embedding(query)


def create_embedding(text):
    words = re.findall(r"\b\w+\b", text.lower())

    vector = [0.0] * 256

    for word in words:
        index = int(
            hashlib.sha256(word.encode()).hexdigest(), 16
        ) % 256

        vector[index] += 1.0

    magnitude = math.sqrt(sum(value * value for value in vector))

    if magnitude:
        vector = [value / magnitude for value in vector]

    return vector
