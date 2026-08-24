"""
Document Processor — Extracts text from PDF, DOCX, PPTX, TXT.
"""
import os
import re
import logging
from typing import Optional

logger = logging.getLogger("document_processor")


def extract_text(file_path: str) -> str:
    """Route extraction by file extension."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        return _extract_pdf(file_path)
    elif ext == ".docx":
        return _extract_docx(file_path)
    elif ext == ".pptx":
        return _extract_pptx(file_path)
    elif ext == ".txt":
        return _extract_txt(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def _extract_pdf(path: str) -> str:
    try:
        import pymupdf
        doc = pymupdf.open(path)
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
        return clean_text(text)
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        return ""


def _extract_docx(path: str) -> str:
    try:
        from docx import Document
        doc = Document(path)
        return clean_text("\n".join(p.text for p in doc.paragraphs))
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return ""


def _extract_pptx(path: str) -> str:
    try:
        from pptx import Presentation
        prs = Presentation(path)
        texts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    texts.append(shape.text)
        return clean_text("\n".join(texts))
    except Exception as e:
        logger.error(f"PPTX extraction failed: {e}")
        return ""


def _extract_txt(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return clean_text(f.read())
    except Exception as e:
        logger.error(f"TXT extraction failed: {e}")
        return ""


def clean_text(text: str) -> str:
    """Clean extracted text for LLM consumption."""
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^\w\s.,;:()\-\[\]%/]', '', text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = 3000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks for LLM processing."""
    if not text:
        return []
    
    # If the text is smaller than a single chunk, return it directly
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    step = max(1, chunk_size - overlap)

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        
        # Prevent infinite loop when reaching the end of the text
        if end == len(text):
            break
            
        start += step

    return chunks
