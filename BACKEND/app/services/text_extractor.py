"""Universal text extractor for multiple document formats (PDF, DOCX, TXT, etc.)."""

import os
import re
from pathlib import Path
from typing import Dict, Optional, Tuple

import fitz  # PyMuPDF


def extract_text(file_path: str) -> Tuple[Dict[int, str], str]:
    """
    Extract text from any supported document format.
    
    Args:
        file_path: Path to document file
        
    Returns:
        Tuple of (page_texts dict, format_detected)
        where page_texts maps page_number (1-based) → text
    """
    file_ext = Path(file_path).suffix.lower()
    
    # Try format-specific extractors
    if file_ext == ".pdf":
        return _extract_pdf(file_path), "pdf"
    elif file_ext in [".docx", ".doc"]:
        return _extract_docx(file_path), "docx"
    elif file_ext in [".txt", ".text"]:
        return _extract_txt(file_path), "txt"
    elif file_ext in [".docm"]:  # Macro-enabled Word
        return _extract_docx(file_path), "docx"
    else:
        # Fallback: try PDF, then TXT
        try:
            return _extract_pdf(file_path), "pdf"
        except Exception:
            return _extract_txt(file_path), "txt"


def _extract_pdf(file_path: str) -> Dict[int, str]:
    """Extract text from PDF (digital + OCR fallback)."""
    page_texts = {}
    
    try:
        # Try digital text extraction first
        doc = fitz.open(file_path)
        for page_num, page in enumerate(doc):
            try:
                text = page.get_text("text")
                # Ensure proper encoding
                text = text.encode("utf-8", errors="ignore").decode("utf-8")
                page_texts[page_num + 1] = text
            except Exception as e:
                print(f"⚠️  Error extracting page {page_num + 1}: {e}")
                page_texts[page_num + 1] = ""
        doc.close()
        
        # Check if extraction was successful
        total_text = "".join(page_texts.values()).strip()
        if len(total_text) < 100:
            # Likely scanned PDF — try OCR
            ocr_texts = _extract_pdf_ocr(file_path)
            if ocr_texts:
                return ocr_texts
                
    except Exception as e:
        print(f"❌ PDF extraction error: {e}")
    
    return page_texts


def _extract_pdf_ocr(file_path: str) -> Optional[Dict[int, str]]:
    """Extract text from scanned PDF using OCR (Tesseract)."""
    try:
        from pdf2image import convert_from_path
        import pytesseract
        
        images = convert_from_path(file_path, dpi=300)
        page_texts = {}
        
        for i, image in enumerate(images):
            try:
                text = pytesseract.image_to_string(image)
                text = text.encode("utf-8", errors="ignore").decode("utf-8")
                page_texts[i + 1] = text
            except Exception as e:
                print(f"⚠️  OCR error on page {i + 1}: {e}")
                page_texts[i + 1] = ""
                
        return page_texts if any(page_texts.values()) else None
        
    except ImportError:
        print("ℹ️  OCR dependencies not available (pdf2image/pytesseract)")
        return None
    except Exception as e:
        print(f"❌ OCR extraction error: {e}")
        return None


def _extract_docx(file_path: str) -> Dict[int, str]:
    """Extract text from DOCX/DOC files."""
    page_texts = {1: ""}  # DOCX doesn't have pages, consolidate to page 1
    
    try:
        from docx import Document
        
        doc = Document(file_path)
        text_parts = []
        
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)
        
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_cells = []
                for cell in row.cells:
                    row_cells.append(cell.text.strip())
                if any(row_cells):
                    text_parts.append(" | ".join(row_cells))
        
        full_text = "\n".join(text_parts)
        full_text = full_text.encode("utf-8", errors="ignore").decode("utf-8")
        page_texts[1] = full_text
        
    except ImportError:
        print("ℹ️  python-docx not available. Install with: pip install python-docx")
    except Exception as e:
        print(f"❌ DOCX extraction error: {e}")
    
    return page_texts


def _extract_txt(file_path: str) -> Dict[int, str]:
    """Extract text from plain text files."""
    page_texts = {1: ""}
    
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
            text = text.encode("utf-8", errors="ignore").decode("utf-8")
            page_texts[1] = text
    except Exception as e:
        print(f"❌ Text file extraction error: {e}")
    
    return page_texts


def get_full_text(page_texts: Dict[int, str]) -> str:
    """Combine all page texts with page markers."""
    if not page_texts or all(not v.strip() for v in page_texts.values()):
        return ""
    
    # If only one page, don't add page markers
    if len(page_texts) == 1:
        return list(page_texts.values())[0].strip()
    
    # Multiple pages: add page markers
    return "\n\n".join(
        f"[Page {page}]\n{text}" 
        for page, text in sorted(page_texts.items())
        if text.strip()
    )


def preprocess_text(text: str) -> str:
    """Clean and normalize extracted text."""
    if not text:
        return ""
    
    # Ensure UTF-8 encoding
    text = text.encode("utf-8", errors="ignore").decode("utf-8")
    
    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    
    # Normalize spaces (but preserve indentation)
    text = re.sub(r"[ \t]+", " ", text)
    
    # Remove common header/footer patterns
    text = re.sub(
        r"\n\s*(?:Page|p\.?)\s*\d+\s*(?:of\s+\d+)?\s*\n",
        "\n",
        text,
        flags=re.IGNORECASE
    )
    
    # Remove special PDF artifacts
    text = re.sub(r"[^\x20-\x7E\n\r\t]", " ", text)
    
    # Fix spacing around punctuation
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    
    return text.strip()


def get_page_count(file_path: str) -> int:
    """Get page count (returns 1 for non-PDF formats)."""
    file_ext = Path(file_path).suffix.lower()
    
    if file_ext == ".pdf":
        try:
            doc = fitz.open(file_path)
            count = len(doc)
            doc.close()
            return count
        except Exception:
            return 0
    
    # Non-PDF formats are treated as single-page documents
    return 1
