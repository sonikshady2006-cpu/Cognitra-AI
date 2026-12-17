import chromadb

from services.embedding_service import (
    generate_embeddings,
    generate_query_embedding
)

# Create a permanent ChromaDB storage folder
client = chromadb.PersistentClient(
    path="backend/chroma_db"
)

# Create or access the document collection
collection = client.get_or_create_collection(
    name="cognitra_documents"
)


def store_chunks(chunks, document_name):
    embeddings = generate_embeddings(chunks)

    ids = [
        f"{document_name}_{i}"
        for i in range(len(chunks))
    ]

    metadatas = [
        {"document": document_name}
        for _ in chunks
    ]

    collection.add(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )


def search_documents(query, n_results=3):
    query_embedding = generate_query_embedding(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )

    return results