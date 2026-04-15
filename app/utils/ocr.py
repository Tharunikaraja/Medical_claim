# app/utils/ocr.py

import pytesseract
from PIL import Image
import os

# Windows path for Tesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Windows path for Poppler (needed for PDF conversion)
POPPLER_PATH = r"C:\poppler-25.12.0\Library\bin"  # Change this if your poppler is installed elsewhere

def extract_text_from_image(file_path: str) -> str:
    """
    Extract text from an image file using pytesseract.
    """
    try:
        image = Image.open(file_path)
        text = pytesseract.image_to_string(image)
        return text
    except Exception as e:
        print(f"OCR Error (image): {e}")
        return ""

def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from a PDF file by converting each page to an image first.
    Requires pdf2image and poppler installed.
    """
    try:
        from pdf2image import convert_from_path

        # Convert PDF to images using Poppler
        pages = convert_from_path(file_path, poppler_path=POPPLER_PATH)
        text = ""
        for page in pages:
            text += pytesseract.image_to_string(page)
        return text
    except Exception as e:
        print(f"OCR Error (PDF): {e}")
        return ""