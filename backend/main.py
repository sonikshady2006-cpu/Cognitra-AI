import os
import uuid
import hashlib
import logging

from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from services.database_service import (
    save_document,
    get_all_documents,
    get_document_by_id,
    get_document_by_hash,
    delete_document,
    create_conversation,
    get_all_conversations,
    get_conversation_by_id,
    get_conversation_messages,
    save_message,
    delete_conversation
)

from services.document_processor import (
    extract_text_from_pdf,
    split_text_into_chunks
)

from services.vector_service import (
    store_chunks,
    search_chunks
)

from services.gemini_service import ask_gemini


# ==================================================
# CONFIGURATION
# ==================================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

load_dotenv(PROJECT_DIR / ".env")

UPLOAD_DIR = BASE_DIR / "uploaded_files"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_UPLOAD_SIZE = 20 * 1024 * 1024

# Existing workspace owner ID.
# Do not change this to another ID.
WORKSPACE_USER_ID = 2


app = FastAPI(
    title="Cognitra AI",
    description="AI-Powered Digital Memory Assistant Using RAG",
    version="2.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://localhost:5174",
    "http://localhost:5175",
    "http://localhost:5176",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:5175",
    "http://127.0.0.1:5176",
    "http://localhost:5177",
    "http://127.0.0.1:5177",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==================================================
# REQUEST MODELS
# ==================================================

class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    conversation_id: int | None = None


class ConversationRequest(BaseModel):
    title: str = Field(default="New Chat", max_length=200)


# ==================================================
# HOME
# ==================================================

@app.get("/")
def home():
    return {
        "message": "Welcome to Cognitra AI!",
        "status": "Backend is running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "application": "Cognitra AI"
    }


# ==================================================
# PDF UPLOAD
# ==================================================

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    user_id = WORKSPACE_USER_ID
    file_path = None

    try:
        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Please select a PDF file."
            )

        original_filename = os.path.basename(file.filename)

        if not original_filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed."
            )

        file_content = await file.read()

        if not file_content:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        if len(file_content) > MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Maximum PDF size is 20 MB."
            )

        if not file_content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file."
            )

        file_hash = hashlib.sha256(file_content).hexdigest()

        existing = get_document_by_hash(file_hash, user_id)

        if existing:
            raise HTTPException(
                status_code=409,
                detail="This PDF is already uploaded."
            )

        safe_filename = f"{uuid.uuid4().hex}_{original_filename}"
        file_path = UPLOAD_DIR / safe_filename

        with open(file_path, "wb") as output_file:
            output_file.write(file_content)

        pages = extract_text_from_pdf(str(file_path))

        if not pages:
            raise HTTPException(
                status_code=400,
                detail="No readable text was found in the PDF."
            )

        total_chunks = 0

        for page in pages:
            page_text = page.get("text", "")

            if not page_text.strip():
                continue

            chunks = split_text_into_chunks(page_text)

            if chunks:
                store_chunks(
                    chunks,
                    original_filename,
                    page["page"],
                    user_id
                )

                total_chunks += len(chunks)

        if total_chunks == 0:
            raise HTTPException(
                status_code=400,
                detail="No text chunks could be created."
            )

        document_id = save_document(
            original_filename,
            str(file_path),
            file_hash,
            user_id
        )

        return {
            "message": "PDF uploaded successfully!",
            "document_id": document_id,
            "filename": original_filename,
            "pages_processed": len(pages),
            "chunks_created": total_chunks
        }

    except HTTPException:
        if file_path and file_path.exists():
            file_path.unlink()
        raise

    except Exception:
        logger.exception("PDF upload failed.")

        if file_path and file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail="PDF upload failed. Please try again."
        )

    finally:
        await file.close()


# ==================================================
# LIST DOCUMENTS
# ==================================================

@app.get("/documents")
def list_documents():

    documents = get_all_documents(WORKSPACE_USER_ID)

    return {
        "documents": documents,
        "count": len(documents)
    }


# ==================================================
# DOWNLOAD DOCUMENT
# ==================================================

@app.get("/documents/{document_id}/download")
def download_document(document_id: int):

    document = get_document_by_id(
        document_id,
        WORKSPACE_USER_ID
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = document["file_path"]

    if not os.path.isfile(file_path):
        raise HTTPException(
            status_code=404,
            detail="PDF file is not available."
        )

    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=document["filename"]
    )


# ==================================================
# DELETE DOCUMENT
# ==================================================

@app.delete("/documents/{document_id}")
def remove_document(document_id: int):

    document = get_document_by_id(
        document_id,
        WORKSPACE_USER_ID
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    success = delete_document(
        document_id,
        WORKSPACE_USER_ID
    )

    if not success:
        raise HTTPException(
            status_code=500,
            detail="Could not delete document."
        )

    file_path = document.get("file_path")

    if file_path and os.path.isfile(file_path):
        try:
            os.remove(file_path)
        except OSError:
            logger.exception("Could not remove PDF file.")

    return {
        "message": "Document deleted successfully."
    }


# ==================================================
# CREATE CONVERSATION
# ==================================================

@app.post("/conversations")
def new_conversation(request: ConversationRequest):

    title = request.title.strip() or "New Chat"

    conversation_id = create_conversation(
        title,
        WORKSPACE_USER_ID
    )

    return {
        "conversation_id": conversation_id,
        "title": title
    }


# ==================================================
# LIST CONVERSATIONS
# ==================================================

@app.get("/conversations")
def list_conversations():

    conversations = get_all_conversations(WORKSPACE_USER_ID)

    return {
        "conversations": conversations,
        "count": len(conversations)
    }


# ==================================================
# GET CONVERSATION AND MESSAGES
# ==================================================

@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: int):

    conversation = get_conversation_by_id(
        conversation_id,
        WORKSPACE_USER_ID
    )

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    messages = get_conversation_messages(
        conversation_id,
        WORKSPACE_USER_ID
    )

    return {
        "conversation": conversation,
        "messages": messages
    }


# ==================================================
# DELETE CONVERSATION
# ==================================================

@app.delete("/conversations/{conversation_id}")
def remove_conversation(conversation_id: int):

    success = delete_conversation(
        conversation_id,
        WORKSPACE_USER_ID
    )

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    return {
        "message": "Conversation deleted successfully."
    }


# ==================================================
# AI ASSISTANT / RAG
# ==================================================

@app.post("/ask")
def ask_question(request: AskRequest):

    user_id = WORKSPACE_USER_ID
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    conversation_id = request.conversation_id

    if conversation_id is None:
        conversation_id = create_conversation(
            question[:60],
            user_id
        )
    else:
        conversation = get_conversation_by_id(
            conversation_id,
            user_id
        )

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

    previous_messages = get_conversation_messages(
        conversation_id,
        user_id
    )

    save_message(
        conversation_id,
        "user",
        question,
        user_id
    )

    try:
        results = search_chunks(
            question,
            user_id,
            limit=5
        ) or []

        # Only use PDF context when the best match
        # passes the relevance threshold.
        relevance_threshold = 0.55

        relevant_results = [
            result for result in results
            if result.get("score", 0) >= relevance_threshold
        ]

        context_parts = []
        sources = []
        seen_sources = set()

        for result in relevant_results:

            document_name = result["document_name"]
            page_number = result["page_number"]
            chunk_text = result["chunk_text"]

            context_parts.append(
                f"Document: {document_name}\n"
                f"Page: {page_number}\n"
                f"Content: {chunk_text}"
            )

            source_key = (document_name, page_number)

            if source_key not in seen_sources:
                seen_sources.add(source_key)

                sources.append({
                    "document": document_name,
                    "page": page_number
                })

        context = "\n\n".join(context_parts)

        answer = ask_gemini(
            question=question,
            context=context,
            history=previous_messages
        )

        save_message(
            conversation_id,
            "assistant",
            answer,
            user_id
        )

        return {
            "conversation_id": conversation_id,
            "question": question,
            "answer": answer,
            "sources": sources
        }

    except Exception:
        logger.exception("AI question answering failed.")

        raise HTTPException(
            status_code=500,
            detail="Could not generate an answer. Please try again."
        )