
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

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    text = text.strip()
    chunks = []

    start = 0

    while start < len(text):

        end = min(start + chunk_size, len(text))

        if end < len(text):
            boundary = text.rfind(
                "\n", start + chunk_size // 2, end
            )

            if boundary == -1:
                boundary = text.rfind(
                    " ", start + chunk_size // 2, end
                )

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(start + 1, end - overlap)

    return chunks
