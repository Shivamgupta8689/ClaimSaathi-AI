from pathlib import Path
from io import BytesIO
import pytesseract
from PIL import Image
from pypdf import PdfReader
from docx import Document

SUPPORTED = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}

def extract_text(filename: str, data: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise ValueError(f"Unsupported file type: {ext}")
    if ext == ".pdf":
        reader = PdfReader(BytesIO(data))
        text = "\\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if text:
            return text
        raise ValueError("No selectable text found in this PDF. For scanned PDFs, convert pages to images and OCR them with Tesseract.")
    if ext == ".docx":
        doc = Document(BytesIO(data))
        return "\\n".join(p.text for p in doc.paragraphs if p.text.strip())
    if ext == ".txt":
        return data.decode("utf-8", errors="replace")
    try:
        return pytesseract.image_to_string(Image.open(BytesIO(data)))
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError("Tesseract OCR is not installed. Install it locally, or upload a text-based PDF/DOCX/TXT.") from exc
