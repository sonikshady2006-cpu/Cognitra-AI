
import os
import re
import fitz  # PyMuPDF


# --------------------------------------------------
# PDF TEXT EXTRACTION
# --------------------------------------------------

def extract_text_from_pdf(file_path, use_ocr=True, language="en"):
    """
    Extract text from a PDF file.

    Returns:
        [
            {"page": 1, "text": "Page content..."},
            {"page": 2, "text": "Page content..."}
        ]
    """

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"PDF file not found: {file_path}")

    if not file_path.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are supported.")

    extracted_pages = []

    try:
        pdf_document = fitz.open(file_path)

        for page_index, page in enumerate(pdf_document):
            page_text = page.get_text("text").strip()

            # Use OCR if the page has no readable text.
            if use_ocr and len(page_text) < 20:
                try:
                    ocr_text = extract_text_using_ocr(
                        page,
                        language
                    )

                    if ocr_text.strip():
                        page_text = ocr_text

                except Exception as ocr_error:
                    print(
                        f"OCR failed on page {page_index + 1}: "
                        f"{ocr_error}"
                    )

            extracted_pages.append({
                "page": page_index + 1,
                "text": clean_text(page_text)
            })

        pdf_document.close()

        return extracted_pages

    except Exception as error:
        raise RuntimeError(
            f"Could not process PDF: {str(error)}"
        )


# --------------------------------------------------
# OCR TEXT EXTRACTION
# --------------------------------------------------

def extract_text_using_ocr(page, language="en"):
    """
    Extract text from a scanned PDF page using EasyOCR.
    """

    import easyocr
    import numpy as np

    # Initialize the OCR reader only when required.
    if not hasattr(extract_text_using_ocr, "reader"):
        extract_text_using_ocr.reader = easyocr.Reader(
            [language],
            gpu=False
        )

    # Convert PDF page into an image.
    pixmap = page.get_pixmap(
        matrix=fitz.Matrix(2, 2),
        alpha=False
    )

    image = np.frombuffer(
        pixmap.samples,
        dtype=np.uint8
    )

    image = image.reshape(
        pixmap.height,
        pixmap.width,
        pixmap.n
    )

    results = extract_text_using_ocr.reader.readtext(
        image,
        detail=0
    )

    return "\n".join(results)


# --------------------------------------------------
# CLEAN EXTRACTED TEXT
# --------------------------------------------------

def clean_text(text):
    """
    Remove unnecessary spaces and blank lines.
    """

    if not text:
        return ""

    text = text.replace("\x00", " ")
    text = text.replace("\r", "\n")

    # Remove excessive spaces.
    text = re.sub(r"[ \t]+", " ", text)

    # Keep paragraph separation but remove excessive blank lines.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# --------------------------------------------------
# SPLIT TEXT INTO CHUNKS
# --------------------------------------------------

def split_text_into_chunks(
    text,
    chunk_size=1000,
    overlap=200
):
    """
    Split text into smaller overlapping chunks.

    Args:
        text: Extracted PDF text.
        chunk_size: Maximum approximate characters per chunk.
        overlap: Characters repeated between consecutive chunks.

    Returns:
        List of text chunks.
    """

    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size."
        )

    text = clean_text(text)

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:

        end = min(start + chunk_size, text_length)

        # Try to end at a sentence or word boundary.
        if end < text_length:
            boundary = text.rfind(". ", start, end)

            if boundary == -1:
                boundary = text.rfind(" ", start, end)

            if boundary > start:
                end = boundary + 1

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= text_length:
            break

        next_start = end - overlap

        # Ensure progress even if the chunk boundary is unusual.
        start = max(next_start, start + 1)

    return chunks


# --------------------------------------------------
# PROCESS COMPLETE PDF
# --------------------------------------------------

def process_pdf(file_path, chunk_size=1000, overlap=200):
    """
    Extract PDF pages and create chunks for each page.

    Returns:
        [
            {
                "page": 1,
                "text": "Extracted page text",
                "chunks": ["Chunk 1", "Chunk 2"]
            }
        ]
    """

    pages = extract_text_from_pdf(file_path)

    processed_pages = []

    for page in pages:

        page_text = page["text"]

        if not page_text:
            continue

        chunks = split_text_into_chunks(
            page_text,
            chunk_size,
            overlap
        )

        processed_pages.append({
            "page": page["page"],
            "text": page_text,
            "chunks": chunks
        })

    return processed_pages
