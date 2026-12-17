
import os
import shutil
import uuid

from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel

from services.database_service import save_document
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

UPLOAD_DIR = "backend/uploaded_files"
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
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        pages = extract_text_from_pdf(file_path)
        total_chunks = 0

        for page in pages:
            chunks = split_text_into_chunks(page["text"])
            total_chunks += len(chunks)

            if chunks:
                store_chunks(
                    chunks,
                    f"{safe_filename}_page_{page['page']}"
                )

        save_document(file.filename, file_path)

        return {
            "message": "PDF uploaded successfully!",
            "filename": file.filename,
            "pages_processed": len(pages),
            "chunks_created": total_chunks
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:
        await file.close()


@app.post("/ask")
def ask_question(request: AskRequest):

    try:
        results = search_chunks(request.question)

        if not results:
            return {
                "answer": "No matching information was found in your uploaded documents.",
                "sources": []
            }

        context = "\n\n".join(
            result["text"] for result in results
        )

        answer = ask_gemini(
            request.question,
            context
        )

        sources = list(set(
            result["document"] for result in results
        ))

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
