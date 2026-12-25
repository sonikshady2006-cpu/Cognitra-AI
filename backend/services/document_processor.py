
import re
import logging

import pymupdf
import easyocr
import numpy as np

from PIL import Image


logger = logging.getLogger(__name__)

# Initialize OCR only when it is first needed.
_ocr_reader = None


def get_ocr_reader(language="en"):
    """Create and reuse the EasyOCR reader."""

    global _ocr_reader

    if _ocr_reader is None:
        logger.info("Initializing EasyOCR. First run may download its model.")

        _ocr_reader = easyocr.Reader(
            [language],
            gpu=False
        )

    return _ocr_reader


def clean_text(text):
    """Clean extracted text."""

    if not text:
        return ""

    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def perform_ocr(page, language="en"):
    """Convert a PDF page to an image and recognize its text."""

    try:
        matrix = pymupdf.Matrix(2, 2)

        pixmap = page.get_pixmap(
            matrix=matrix,
            alpha=False
        )

        image = Image.frombytes(
            "RGB",
            [pixmap.width, pixmap.height],
            pixmap.samples
        )

        image_array = np.asarray(image)

        reader = get_ocr_reader(language)

        results = reader.readtext(
            image_array,
            detail=0,
            paragraph=True
        )

        return clean_text("\n".join(results))

    except Exception as error:
        logger.exception("OCR failed")

        raise RuntimeError(
            f"OCR failed on page {page.number + 1}: {error}"
        ) from error


def combine_text(native_text, ocr_text):
    """Combine native and OCR text while removing exact duplicate lines."""

    combined_lines = []
    seen = set()

    for source in [native_text, ocr_text]:

        for line in source.splitlines():

            line = line.strip()

            if not line:
                continue

            normalized = re.sub(
                r"\s+",
                " ",
                line
            ).lower()

            if normalized not in seen:
                seen.add(normalized)
                combined_lines.append(line)

    return "\n".join(combined_lines)


def extract_text_from_pdf(file_path, use_ocr=True, language="en"):
    """
    Extract text from normal, scanned and mixed PDFs.
    Native extraction and OCR are combined page by page.
    """

    pages = []

    try:
        with pymupdf.open(file_path) as document:

            if document.needs_pass:
                raise ValueError(
                    "Password-protected PDFs are not supported."
                )

            total_pages = len(document)

            for page_number, page in enumerate(document, start=1):

                logger.info(
                    "Processing page %s of %s",
                    page_number,
                    total_pages
                )

                # Extract selectable PDF text first.
                native_text = clean_text(
                    page.get_text("text")
                )

                ocr_text = ""

                # OCR every page to capture text inside photographs too.
                if use_ocr:
                    ocr_text = perform_ocr(
                        page,
                        language
                    )

                final_text = combine_text(
                    native_text,
                    ocr_text
                )

                if final_text:

                    pages.append({
                        "page": page_number,
                        "text": final_text
                    })

            logger.info(
                "PDF processing complete: %s total pages, %s readable pages",
                total_pages,
                len(pages)
            )

        return pages

    except ValueError:
        raise

    except Exception as error:
        logger.exception("PDF processing failed")

        raise RuntimeError(
            f"Could not process PDF: {error}"
        ) from error


def split_text_into_chunks(text, chunk_size=1000, overlap=200):
    """Split text into overlapping chunks."""

    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be non-negative and smaller than chunk size."
        )

    text = clean_text(text)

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
