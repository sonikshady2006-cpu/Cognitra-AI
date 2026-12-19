
from pypdf import PdfReader
import re


def extract_text_from_pdf(file_path):
    reader = PdfReader(file_path)
    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        if text.strip():
            text = re.sub(r"[ \t]+", " ", text)
            text = re.sub(r"\n{3,}", "\n\n", text)

            pages.append({
                "page": page_number,
                "text": text.strip()
            })

    return pages


def split_text_into_chunks(text, chunk_size=1000, overlap=200):
    chunks = []

    paragraphs = [
        p.strip() for p in text.split("\n")
        if p.strip()
    ]

    current_chunk = ""

    for paragraph in paragraphs:
        if len(current_chunk) + len(paragraph) <= chunk_size:
            current_chunk += paragraph + "\n"
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())

            current_chunk = paragraph + "\n"

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks
