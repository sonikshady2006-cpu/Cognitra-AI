
import os
import uuid
import hashlib
import re
import logging
import secrets
import bcrypt

from fastapi import FastAPI, UploadFile, File, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from services.database_service import (
    register_user,
    get_user_by_email,
    save_user_session,
    get_user_by_token,
    delete_user_session,
    save_document,
    get_all_documents,
    get_document_by_hash,
    get_document_by_id,
    delete_document,
    create_conversation,
    save_message,
    get_all_conversations,
    get_conversation_messages,
    delete_conversation
)

from services.document_processor import (
    extract_text_from_pdf,
    split_text_into_chunks
)

from services.vector_service import store_chunks, search_chunks
from services.gemini_service import ask_gemini


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Cognitra AI",
    description="AI-Powered Digital Memory Assistant Using Semantic Search and RAG",
    version="1.2"
)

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
    allow_headers=["*"]
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploaded_files")

os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_UPLOAD_SIZE = 20 * 1024 * 1024


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    conversation_id: int | None = None


class ConversationRequest(BaseModel):
    title: str = Field(default="New Chat", max_length=200)


# --------------------------------------------------
# QUESTION DETECTION
# --------------------------------------------------

def normalize_question(question: str) -> str:
    text = question.lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def is_exam_follow_up(question: str) -> bool:
    text = normalize_question(question)

    patterns = [
        r"\b(5|five|10|ten)[ -]?marks?\b",
        r"\bexam[ -]?friendly\b",
        r"\bexam answer\b",
        r"\bwrite.*marks answer\b",
        r"\bmake.*marks answer\b",
        r"\bprepare.*marks answer\b",
        r"\bexpand.*answer\b",
        r"\bmake.*answer.*(longer|detailed)\b",
        r"\banswer.*(too short|very short)\b",
        r"\badd more points\b",
        r"\bmore detailed answer\b",
        r"\bexplain.*in detail\b",
        r"\belaborate\b",
        r"\badd examples\b"
    ]

    return any(re.search(pattern, text) for pattern in patterns)


def is_follow_up_question(question: str) -> bool:
    text = normalize_question(question)

    exact_patterns = [
        r"^(please )?tell me (more|in detail)$",
        r"^(please )?explain( it| that| this)? in detail$",
        r"^(please )?explain( it| that| this)?( in)? (simple|easy) words$",
        r"^(please )?explain( it| that| this)? simply$",
        r"^(please )?elaborate( on it| on that)?$",
        r"^(please )?give (me )?(an )?examples?$",
        r"^(please )?continue$",
        r"^(please )?go on$",
        r"^(please )?make it (simpler|shorter|easier)$",
        r"^(please )?summarize (it|that|this)$",
        r"^(please )?why$",
        r"^(please )?how$",
        r"^what do you mean$",
        r"^can you explain( it| that| this)?$",
        r"^tell me more about (it|that|this)$",
        r"^what about (it|that|this)$",
        r"^in simple words$",
        r"^in detail$",
        r"^more details$",
        r"^explain this$",
        r"^explain that$"
    ]

    if any(re.match(pattern, text) for pattern in exact_patterns):
        return True

    reference_patterns = [
        r"\b(he|she|they|it|him|her|them)\b",
        r"\b(his|hers|their|its)\b",
        r"\b(this|that|these|those)\b"
    ]

    words = text.split()

    if len(words) <= 15:
        return any(
            re.search(pattern, text)
            for pattern in reference_patterns
        )

    return False


def is_document_question(question: str) -> bool:
    text = normalize_question(question)

    patterns = [
        r"\bpdfs?\b",
        r"\buploaded documents?\b",
        r"\buploaded files?\b",
        r"\bmy documents?\b",
        r"\bmy notes\b",
        r"\buploaded notes\b",
        r"\baccording to (the )?(pdf|document|notes)\b",
        r"\bfrom (the )?(pdf|document|notes)\b",
        r"\bin (the )?(pdf|document|notes)\b",
        r"\bbased on (the )?(pdf|document|notes)\b",
        r"\bwhat does (the )?(pdf|document|notes) say\b",
        r"\bcontent of (the )?(pdf|document|notes)\b"
    ]

    return any(re.search(pattern, text) for pattern in patterns)


def get_previous_document_question(history: list) -> str | None:
    """Find the latest document question without crossing a new topic."""

    for message in reversed(history):

        if message.get("role") != "user":
            continue

        previous_question = message.get("content", "").strip()

        if not previous_question:
            continue

        if is_document_question(previous_question):
            return previous_question

        if (
            is_follow_up_question(previous_question)
            or is_exam_follow_up(previous_question)
        ):
            continue

        return None

    return None


# --------------------------------------------------
# ORIGINAL PDF RETRIEVAL
# --------------------------------------------------

def is_file_request(question: str) -> bool:
    """Detect requests to retrieve an uploaded file."""

    text = normalize_question(question)

    action_pattern = (
        r"\b(give|send|fetch|download|get|retrieve|find|"
        r"open|show|provide)\b"
    )

    file_pattern = (
        r"\b(pdf|file|document|notes|uploaded document)\b"
    )

    return bool(
        re.search(action_pattern, text)
        and re.search(file_pattern, text)
    )


def find_requested_documents(question: str):
    """
    Match the requested filename against saved documents.
    This does not read or analyse PDF contents.
    """

    documents = get_all_documents()

    text = normalize_question(question)

    # First check complete filenames.
    for document in documents:

        filename = document["filename"].lower()

        if filename in text:
            return [document]

    # Remove common request words and file-type words.
    cleaned = re.sub(
        r"\b(give|send|fetch|download|get|retrieve|find|open|"
        r"show|provide|me|my|please|the|a|an|pdf|file|"
        r"document|notes|uploaded)\b",
        " ",
        text
    )

    cleaned = re.sub(r"[^a-z0-9._\-\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if not cleaned:
        return []

    matches = []

    for document in documents:

        filename = document["filename"].lower()
        stem = os.path.splitext(filename)[0]

        if stem and (
            stem in cleaned
            or cleaned in stem
        ):
            matches.append(document)
            continue

        # Match filename words for natural-language requests.
        filename_words = set(
            re.findall(r"[a-z0-9]+", stem)
        )

        requested_words = set(
            re.findall(r"[a-z0-9]+", cleaned)
        )

        if requested_words and requested_words.issubset(filename_words):
            matches.append(document)

    return matches


# --------------------------------------------------
# HOME API
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Cognitra AI!",
        "status": "Backend is running"
    }


# --------------------------------------------------
# DOCUMENT APIs
# --------------------------------------------------

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    file_path = None

    try:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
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
                detail="PDF size cannot exceed 20 MB."
            )

        if not file_content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is not a valid PDF."
            )

        file_hash = hashlib.sha256(file_content).hexdigest()

        existing = get_document_by_hash(file_hash)

        if existing:
            return {
                "message": "This PDF is already uploaded!",
                "filename": existing["filename"],
                "duplicate": True
            }

        original_filename = os.path.basename(file.filename)
        safe_filename = f"{uuid.uuid4()}_{original_filename}"

        file_path = os.path.join(UPLOAD_DIR, safe_filename)

        with open(file_path, "wb") as buffer:
            buffer.write(file_content)

        pages = extract_text_from_pdf(file_path)

        if not pages:
            raise HTTPException(
                status_code=400,
                detail="No readable text was found in this PDF."
            )

        total_chunks = 0

        for page in pages:

            page_text = page.get("text", "")
            chunks = split_text_into_chunks(page_text)

            total_chunks += len(chunks)

            if chunks:
                store_chunks(
                    chunks,
                    original_filename,
                    page["page"]
                )

        if total_chunks == 0:
            raise HTTPException(
                status_code=400,
                detail="No text chunks could be created from this PDF."
            )

        save_document(
            original_filename,
            file_path,
            file_hash
        )

        logger.info("Document uploaded: %s", original_filename)

        return {
            "message": "PDF uploaded successfully!",
            "filename": original_filename,
            "pages_processed": len(pages),
            "chunks_created": total_chunks,
            "duplicate": False
        }

    except HTTPException:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
        raise

    except Exception:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)

        logger.exception("PDF upload failed")

        raise HTTPException(
            status_code=500,
            detail="PDF upload failed. Please try again."
        )

    finally:
        await file.close()


@app.get("/documents")
def list_documents():

    try:
        documents = get_all_documents()

        return {
            "documents": documents
        }

    except Exception:
        logger.exception("Could not retrieve documents")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve documents."
        )


@app.get("/documents/{document_id}/download")
def download_document(document_id: int):

    document = get_document_by_id(document_id)

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = document.get("file_path")

    if not file_path or not os.path.isfile(file_path):
        raise HTTPException(
            status_code=404,
            detail="Original PDF file is not available."
        )

    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=os.path.basename(document["filename"]),
        content_disposition_type="attachment"
    )


@app.delete("/documents/{document_id}")
def remove_document(document_id: int):

    try:
        success = delete_document(document_id)

        if not success:
            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        return {
            "message": "Document deleted successfully!"
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Document deletion failed")

        raise HTTPException(
            status_code=500,
            detail="Could not delete the document."
        )


# --------------------------------------------------
# CHAT HISTORY APIs
# --------------------------------------------------

@app.post("/conversations")
def new_conversation(request: ConversationRequest):

    try:
        title = request.title.strip() or "New Chat"

        conversation_id = create_conversation(title)

        return {
            "conversation_id": conversation_id,
            "title": title
        }

    except Exception:
        logger.exception("Conversation creation failed")

        raise HTTPException(
            status_code=500,
            detail="Could not create a conversation."
        )


@app.get("/conversations")
def list_conversations():

    try:
        return {
            "conversations": get_all_conversations()
        }

    except Exception:
        logger.exception("Conversation listing failed")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve conversations."
        )


@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: int):

    try:
        conversations = get_all_conversations()

        conversation = next(
            (
                item for item in conversations
                if item["id"] == conversation_id
            ),
            None
        )

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

        messages = get_conversation_messages(conversation_id)

        return {
            "conversation": conversation,
            "messages": messages
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Conversation retrieval failed")

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve conversation."
        )


@app.delete("/conversations/{conversation_id}")
def remove_conversation(conversation_id: int):

    try:
        success = delete_conversation(conversation_id)

        if not success:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

        return {
            "message": "Conversation deleted successfully!"
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Conversation deletion failed")

        raise HTTPException(
            status_code=500,
            detail="Could not delete conversation."
        )


# --------------------------------------------------
# AI QUESTION-ANSWERING API
# --------------------------------------------------

@app.post("/ask")
def ask_question(request: AskRequest):

    try:
        question = request.question.strip()

        if not question:
            raise HTTPException(
                status_code=400,
                detail="Question cannot be empty."
            )

        conversation_id = request.conversation_id

        if conversation_id is None:
            conversation_id = create_conversation(
                question[:60]
            )

        else:
            conversations = get_all_conversations()

            conversation_exists = any(
                item["id"] == conversation_id
                for item in conversations
            )

            if not conversation_exists:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found."
                )

        previous_messages = get_conversation_messages(
            conversation_id
        )

        # Save the current user message.
        save_message(
            conversation_id,
            "user",
            question
        )

        # ------------------------------------------
        # HANDLE ORIGINAL PDF RETRIEVAL REQUESTS
        # ------------------------------------------

        if is_file_request(question):

            requested_documents = find_requested_documents(question)

            if len(requested_documents) == 1:

                document = requested_documents[0]

                file_path = get_document_by_id(
                    document["id"]
                )

                if not file_path or not os.path.isfile(
                    file_path["file_path"]
                ):
                    answer = (
                        "I found the document record, but the original "
                        "PDF file is not available on the server."
                    )

                else:
                    answer = (
                        f"I found your PDF: **{document['filename']}**\n\n"
                        f"[Download {document['filename']}]"
                        f"(http://127.0.0.1:8000/documents/"
                        f"{document['id']}/download)"
                    )

            elif len(requested_documents) > 1:

                answer = "I found multiple matching documents:\n\n"

                for document in requested_documents:

                    answer += (
                        f"- [{document['filename']}]"
                        f"(http://127.0.0.1:8000/documents/"
                        f"{document['id']}/download)\n"
                    )

                answer += "\nPlease specify which document you want."

            else:

                answer = (
                    "I couldn't find a matching PDF in your uploaded "
                    "documents. Please check the filename and try again."
                )

            save_message(
                conversation_id,
                "assistant",
                answer
            )

            return {
                "conversation_id": conversation_id,
                "question": question,
                "answer": answer,
                "sources": []
            }

        # ------------------------------------------
        # NORMAL AI AND RAG QUESTION ANSWERING
        # ------------------------------------------

        follow_up = (
            bool(previous_messages)
            and (
                is_follow_up_question(question)
                or is_exam_follow_up(question)
            )
        )

        explicit_document_question = is_document_question(question)

        previous_document_question = (
            get_previous_document_question(previous_messages)
            if follow_up
            else None
        )

        document_mode = (
            explicit_document_question
            or (
                follow_up
                and previous_document_question is not None
            )
        )

        results = []
        context = ""

        if document_mode:

            search_query = (
                question
                if explicit_document_question
                else previous_document_question
            )

            results = search_chunks(search_query) or []

            if results:
                context = "\n\n".join(
                    (
                        f"Document: {result['document']}\n"
                        f"Page: {result['page']}\n"
                        f"Content: {result['text']}"
                    )
                    for result in results
                )

        if document_mode and not results:

            answer = (
                "I couldn't find relevant information about "
                "this topic in the uploaded PDF passages. "
                "Please try different keywords or check "
                "whether the correct PDF has been uploaded."
            )

        else:

            answer = ask_gemini(
                question=question,
                context=context,
                history=previous_messages
            )

        save_message(
            conversation_id,
            "assistant",
            answer
        )

        sources = []
        seen_sources = set()

        for result in results:

            source_key = (
                result["document"],
                result["page"]
            )

            if source_key not in seen_sources:

                seen_sources.add(source_key)

                sources.append({
                    "document": result["document"],
                    "page": result["page"]
                })

        return {
            "conversation_id": conversation_id,
            "question": question,
            "answer": answer,
            "sources": sources
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Question answering failed")

        raise HTTPException(
            status_code=500,
            detail="Could not generate an answer. Please try again."
        )
        
@app.post("/register")
def register(request: RegisterRequest):
    existing_user = get_user_by_email(request.email)

    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    password_hash = bcrypt.hashpw(
        request.password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    register_user(request.name, request.email, password_hash)

    return {"message": "Registration successful"}


@app.post("/login")
def login(request: LoginRequest):
    user = get_user_by_email(request.email)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    password_correct = bcrypt.checkpw(
        request.password.encode("utf-8"),
        user["password_hash"].encode("utf-8")
    )

    if not password_correct:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = secrets.token_urlsafe(32)
    save_user_session(user["id"], token)

    return {
        "message": "Login successful",
        "token": token,
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"]
        }
    }


@app.get("/auth/me")
def get_current_user(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = authorization.replace("Bearer ", "", 1)
    user = get_user_by_token(token)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid session")

    return {"user": user}
