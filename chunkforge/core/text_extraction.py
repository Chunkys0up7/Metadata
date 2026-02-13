import os
import fitz  # PyMuPDF
from docx import Document as DocxDocument
import markdown

def extract_text_from_pdf(file_path):
    """Extracts text from a PDF file using PyMuPDF."""
    text = ""
    doc = fitz.open(file_path)
    for page in doc:
        text += page.get_text()
    return text

def extract_text_from_docx(file_path):
    """Extracts text from a DOCX file using python-docx."""
    doc = DocxDocument(file_path)
    full_text = []
    for para in doc.paragraphs:
        full_text.append(para.text)
    return "\n".join(full_text)

def extract_text_from_md(file_path):
    """Extracts text from a Markdown file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()

def extract_text_from_txt(file_path):
    """Extracts text from a TXT file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()

def get_text_extractor(file_format):
    """Returns the appropriate text extractor function based on file format."""
    extractors = {
        "pdf": extract_text_from_pdf,
        "docx": extract_text_from_docx,
        "md": extract_text_from_md,
        "txt": extract_text_from_txt,
        "html": extract_text_from_txt  # Treat HTML as plain text for now, or could use BeautifulSoup
    }
    return extractors.get(file_format.lower())

def extract_text(file_path, file_format):
    """Extracts text from a file based on its format."""
    extractor = get_text_extractor(file_format)
    if extractor:
        return extractor(file_path)
    else:
        raise ValueError(f"Unsupported file format: {file_format}")
