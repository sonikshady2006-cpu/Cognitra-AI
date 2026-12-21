
import os
import uuid
import hashlib

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from services.database_service import (
    save_document,
    get_all_documents,
    get_document_by_hash,
    delete_document
)

from services.document_processor import (
    extract_text_from_pdf,
    split_text_into_chunks
)

from services.vector_service import store_chunks, search_chunks
from services.gemini_service import ask_gemini


app = FastAPI(
    title="Cognitra AI",
    description="AI-Powered Digital Memory Assistant",
    version="1.0"
)

# Allow the React frontend to communicate with FastAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploaded_files")

os.makedirs(UPLOAD_DIR, exist_ok=True)


class AskRequest(BaseModel):
    question: str


@app.get("/")
def home():
    return {"message": "Welcome to Cognitra AI!"}


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    safe_filename = (
        f"{uuid.uuid4()}_{os.path.basename(file.filename)}"
    )
    file_path = os.path.join(UPLOAD_DIR, safe_filename)

    try:
        file_content = await file.read()
        file_hash = hashlib.sha256(file_content).hexdigest()

        existing = get_document_by_hash(file_hash)

        if existing:
            return {
                "message": "This PDF is already uploaded!",
                "filename": existing["filename"],
                "duplicate": True
            }

        with open(file_path, "wb") as buffer:
            buffer.write(file_content)

        pages = extract_text_from_pdf(file_path)
        total_chunks = 0

        for page in pages:
            chunks = split_text_into_chunks(page["text"])
            total_chunks += len(chunks)

            if chunks:
                store_chunks(
                    chunks,
                    file.filename,
                    page["page"]
                )

        save_document(file.filename, file_path, file_hash)

        return {
            "message": "PDF uploaded successfully!",
            "filename": file.filename,
            "pages_processed": len(pages),
            "chunks_created": total_chunks,
            "duplicate": False
        }

    except Exception as error:
        if os.path.exists(file_path):
            os.remove(file_path)

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:
        await file.close()


@app.get("/documents")
def list_documents():
    return {
        "documents": get_all_documents()
    }


@app.delete("/documents/{document_id}")
def remove_document(document_id: int):

    success = delete_document(document_id)

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return {
        "message": "Document deleted successfully!"
    }


@app.post("/ask")
def ask_question(request: AskRequest):

    try:
        results = search_chunks(request.question)

        if not results:
            return {
                "question": request.question,
                "answer": "No matching information was found.",
                "sources": []
            }

        context = "\n\n".join(
            result["text"] for result in results
        )

        answer = ask_gemini(request.question, context)

        sources = [
            {
                "document": result["document"],
                "page": result["page"]
            }
            for result in results
        ]

        return {
            "question": request.question,
            "answer": answer,
            "sources": sources
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
