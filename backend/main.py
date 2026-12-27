
import os
import re
import uuid
import hashlib
import secrets
import logging
import smtplib
import ssl

from pathlib import Path
from email.message import EmailMessage

import bcrypt

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Header,
    Depends
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from dotenv import load_dotenv

from services.database_service import (
    register_user,
    get_user_by_email,
    get_user_by_token,
    save_user_session,
    delete_user_session,
    get_user_by_id,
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
    search_chunks,
    delete_document_chunks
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
    "http://127.0.0.1:5173",
    "http://127.0.0.1:5174",
    "http://127.0.0.1:5175"
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==================================================
# REQUEST MODELS
# ==================================================

class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=72)


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=72)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    conversation_id: int | None = None


class ConversationRequest(BaseModel):
    title: str = Field(default="New Chat", max_length=200)


# ==================================================
# EMAIL CONFIRMATION
# ==================================================

def send_registration_email(recipient_email, recipient_name):

    sender_email = os.getenv("EMAIL_ADDRESS", "").strip()

    app_password = os.getenv(
        "EMAIL_APP_PASSWORD", ""
    ).replace(" ", "").strip()

    if not sender_email or not app_password:
        logger.warning(
            "Email settings are missing. Registration email skipped."
        )
        return False

    message = EmailMessage()

    message["Subject"] = "Welcome to Cognitra AI!"
    message["From"] = sender_email
    message["To"] = recipient_email

    message.set_content(
        f"""
Hello {recipient_name},

Your account has been successfully registered with Cognitra AI.

You can now log in and use your personal AI workspace.

Thank you,
Cognitra AI Team
"""
    )

    try:
        context = ssl.create_default_context()

        with smtplib.SMTP(
            "smtp.gmail.com",
            587,
            timeout=20
        ) as server:

            server.ehlo()
            server.starttls(context=context)
            server.ehlo()

            server.login(sender_email, app_password)
            server.send_message(message)

        return True

    except Exception:
        logger.exception("Registration email could not be sent.")
        return False


# ==================================================
# AUTHENTICATION
# ==================================================

def require_user(
    authorization: str | None = Header(default=None)
):

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Please log in to continue."
        )

    token = authorization.split(" ", 1)[1].strip()

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Invalid session."
        )

    user = get_user_by_token(token)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Session expired. Please log in again."
        )

    return user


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
# REGISTRATION
# ==================================================

@app.post("/register")
def register(request: RegisterRequest):

    name = request.name.strip()
    email = request.email.strip().lower()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Please enter your name."
        )

    if not re.fullmatch(
        r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
        email
    ):
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid email address."
        )

    if get_user_by_email(email):
        raise HTTPException(
            status_code=409,
            detail="This email is already registered."
        )

    password_hash = bcrypt.hashpw(
        request.password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    try:

        user_id = register_user(
            name,
            email,
            password_hash
        )

        if not user_id:
            raise HTTPException(
                status_code=409,
                detail="This email is already registered."
            )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Registration failed.")

        raise HTTPException(
            status_code=500,
            detail="Account registration failed."
        )

    email_sent = send_registration_email(email, name)

    return {
        "message": (
            "Registration successful. Confirmation email sent."
            if email_sent
            else
            "Account created. Confirmation email could not be sent."
        ),
        "email_sent": email_sent,
        "user": {
            "id": user_id,
            "name": name,
            "email": email
        }
    }


# ==================================================
# LOGIN
# ==================================================

@app.post("/login")
def login(request: LoginRequest):

    email = request.email.strip().lower()

    user = get_user_by_email(email)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    password_correct = bcrypt.checkpw(
        request.password.encode("utf-8"),
        user["password_hash"].encode("utf-8")
    )

    if not password_correct:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    token = secrets.token_urlsafe(32)

    save_user_session(
        user["id"],
        token
    )

    return {
        "message": "Login successful",
        "token": token,
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"]
        }
    }


# ==================================================
# CURRENT USER / SETTINGS
# ==================================================

@app.get("/auth/me")
def current_user(user: dict = Depends(require_user)):

    profile = get_user_by_id(user["id"])

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    return {
        "user": profile
    }


@app.get("/profile")
def get_profile(user: dict = Depends(require_user)):

    return {
        "user": get_user_by_id(user["id"])
    }


# ==================================================
# LOGOUT
# ==================================================

@app.post("/logout")
def logout(
    authorization: str | None = Header(default=None)
):

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Not authenticated."
        )

    token = authorization.split(" ", 1)[1].strip()

    delete_user_session(token)

    return {
        "message": "Logged out successfully."
    }


# ==================================================
# PDF UPLOAD
# ==================================================

@app.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    user: dict = Depends(require_user)
):

    user_id = user["id"]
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

        file_hash = hashlib.sha256(
            file_content
        ).hexdigest()

        existing = get_document_by_hash(
            file_hash,
            user_id
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="This PDF is already uploaded."
            )

        safe_filename = (
            f"{uuid.uuid4().hex}_{original_filename}"
        )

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
def list_documents(user: dict = Depends(require_user)):

    documents = get_all_documents(user["id"])

    return {
        "documents": documents,
        "count": len(documents)
    }


# ==================================================
# DOWNLOAD DOCUMENT
# ==================================================

@app.get("/documents/{document_id}/download")
def download_document(
    document_id: int,
    user: dict = Depends(require_user)
):

    document = get_document_by_id(
        document_id,
        user["id"]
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
def remove_document(
    document_id: int,
    user: dict = Depends(require_user)
):

    document = get_document_by_id(
        document_id,
        user["id"]
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    success = delete_document(
        document_id,
        user["id"]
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
def new_conversation(
    request: ConversationRequest,
    user: dict = Depends(require_user)
):

    title = request.title.strip() or "New Chat"

    conversation_id = create_conversation(
        title,
        user["id"]
    )

    return {
        "conversation_id": conversation_id,
        "title": title
    }


# ==================================================
# LIST CONVERSATIONS
# ==================================================

@app.get("/conversations")
def list_conversations(user: dict = Depends(require_user)):

    conversations = get_all_conversations(user["id"])

    return {
        "conversations": conversations,
        "count": len(conversations)
    }


# ==================================================
# GET CONVERSATION AND MESSAGES
# ==================================================

@app.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: int,
    user: dict = Depends(require_user)
):

    conversation = get_conversation_by_id(
        conversation_id,
        user["id"]
    )

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    messages = get_conversation_messages(
        conversation_id,
        user["id"]
    )

    return {
        "conversation": conversation,
        "messages": messages
    }


# ==================================================
# DELETE CONVERSATION
# ==================================================

@app.delete("/conversations/{conversation_id}")
def remove_conversation(
    conversation_id: int,
    user: dict = Depends(require_user)
):

    success = delete_conversation(
        conversation_id,
        user["id"]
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
def ask_question(
    request: AskRequest,
    user: dict = Depends(require_user)
):

    user_id = user["id"]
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

        # Search the logged-in user's uploaded PDF chunks.
        results = search_chunks(
            question,
            user_id,
            limit=5
        )

        context_parts = []
        sources = []
        seen_sources = set()

        for result in results:

            document_name = result["document_name"]
            page_number = result["page_number"]
            chunk_text = result["chunk_text"]

            context_parts.append(
                f"""
Document: {document_name}
Page: {page_number}
Content: {chunk_text}
"""
            )

            source_key = (
                document_name,
                page_number
            )

            if source_key not in seen_sources:

                seen_sources.add(source_key)

                sources.append({
                    "document": document_name,
                    "page": page_number
                })

        context = "\n\n".join(context_parts)

        # Gemini uses PDF context when relevant information exists.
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
