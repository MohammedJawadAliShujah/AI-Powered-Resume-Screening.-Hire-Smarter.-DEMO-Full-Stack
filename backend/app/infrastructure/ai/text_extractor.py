"""
AI Layer: Text Extraction from PDF and DOCX files.
Supports pdfplumber (primary) with PyMuPDF fallback for PDFs,
and python-docx for DOCX files.
"""
import logging
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from a PDF file.
    Tries pdfplumber first, falls back to PyMuPDF.
    """
    text = ""

    # Primary: pdfplumber
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            page_texts = []
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    page_texts.append(page_text)
            text = "\n".join(page_texts)

        if text.strip():
            logger.info(f"[pdfplumber] Extracted {len(text)} chars from {file_path}")
            return _clean_text(text)
    except Exception as e:
        logger.warning(f"[pdfplumber] Failed for {file_path}: {e}")

    # Fallback: PyMuPDF
    try:
        import fitz
        doc = fitz.open(file_path)
        page_texts = []
        for page in doc:
            page_texts.append(page.get_text())
        doc.close()
        text = "\n".join(page_texts)

        if text.strip():
            logger.info(f"[PyMuPDF] Extracted {len(text)} chars from {file_path}")
            return _clean_text(text)
    except Exception as e:
        logger.warning(f"[PyMuPDF] Failed for {file_path}: {e}")

    logger.error(f"Failed to extract text from PDF: {file_path}")
    return ""


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from a DOCX file using python-docx."""
    try:
        from docx import Document
        doc = Document(file_path)

        paragraphs = []
        # Main body paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)

        # Tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text)

        text = "\n".join(paragraphs)
        logger.info(f"[python-docx] Extracted {len(text)} chars from {file_path}")
        return _clean_text(text)
    except Exception as e:
        logger.error(f"[python-docx] Failed for {file_path}: {e}")
        return ""


def extract_text(file_path: str, file_type: str) -> str:
    """
    Universal text extractor. Dispatches by file type.
    
    Args:
        file_path: Absolute path to the file
        file_type: 'pdf' or 'docx'
    
    Returns:
        Extracted and cleaned text string
    """
    file_type = file_type.lower().lstrip(".")

    if file_type == "pdf":
        return extract_text_from_pdf(file_path)
    elif file_type in ("docx", "doc"):
        return extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")


def _clean_text(text: str) -> str:
    """
    Clean extracted text: remove excessive whitespace,
    fix common encoding artifacts, normalize line breaks.
    """
    if not text:
        return ""

    # Fix common PDF extraction artifacts
    text = re.sub(r'\x00', '', text)  # null bytes
    text = re.sub(r'\uf0b7', '•', text)  # bullet point
    text = re.sub(r'\u2022', '•', text)  # another bullet

    # Normalize whitespace
    text = re.sub(r' {2,}', ' ', text)  # multiple spaces → one
    text = re.sub(r'\t+', ' ', text)  # tabs → space

    # Normalize line breaks
    text = re.sub(r'\r\n', '\n', text)
    text = re.sub(r'\r', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)  # max 2 consecutive newlines

    return text.strip()
