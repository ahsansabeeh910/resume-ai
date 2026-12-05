import math
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from pdfminer.high_level import extract_text
from pdfminer.pdfpage import PDFPage


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract all text content from a PDF file."""
    try:
        text = extract_text(pdf_path)
        return text.strip()
    except Exception as e:
        raise ValueError(f"Failed to extract text from PDF: {str(e)}")


def count_pdf_pages(pdf_path: str) -> int:
    """Count the number of pages in a PDF file."""
    try:
        with open(pdf_path, 'rb') as f:
            pages = list(PDFPage.get_pages(f))
            return len(pages)
    except Exception as e:
        raise ValueError(f"Failed to count PDF pages: {str(e)}")


def extract_text_from_docx(docx_path: str) -> str:
    """Extract text from paragraphs and tables of a .docx file without heavy external deps."""
    try:
        with zipfile.ZipFile(docx_path, 'r') as zf:
            if 'word/document.xml' not in zf.namelist():
                raise ValueError("Invalid DOCX archive: missing word/document.xml")
            xml_bytes = zf.read('word/document.xml')

        root = ET.fromstring(xml_bytes)
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        lines: list[str] = []
        for para in root.findall('.//w:p', ns):
            texts = [node.text for node in para.findall('.//w:t', ns) if node.text]
            joined = "".join(texts).strip()
            if joined:
                lines.append(joined)
        return "\n".join(lines).strip()
    except Exception as e:
        raise ValueError(f"Failed to extract text from DOCX: {str(e)}")


def count_docx_pages(docx_path: str, extracted_text: str = "") -> int:
    """Read page count from DOCX app.xml metadata or estimate from word count."""
    try:
        with zipfile.ZipFile(docx_path, 'r') as zf:
            if 'docProps/app.xml' in zf.namelist():
                root = ET.fromstring(zf.read('docProps/app.xml'))
                for elem in root.iter():
                    if elem.tag.endswith('Pages') and elem.text and elem.text.isdigit():
                        pages = int(elem.text)
                        if pages > 0:
                            return pages
    except Exception:
        pass
    words = len(extracted_text.split())
    return max(1, math.ceil(words / 450)) if words else 1


def extract_resume_document(file_path: str) -> tuple[str, int, str]:
    """Unified multi-format document parser supporting .pdf and .docx."""
    ext = Path(file_path).suffix.lower()
    if ext == ".docx":
        text = extract_text_from_docx(file_path)
        pages = count_docx_pages(file_path, text)
        return text, pages, "docx"
    text = extract_text_from_pdf(file_path)
    pages = count_pdf_pages(file_path)
    return text, pages, "pdf"
