import pdfplumber
import docx
from PIL import Image
import easyocr
import os

# ----------------------------
# INIT EASYOCR (LOAD ONCE)
# ----------------------------
reader = easyocr.Reader(['en'], gpu=False)


# ----------------------------
# EXTRACT TEXT FROM FILE
# ----------------------------
def extract_text(file_path):

    if not os.path.exists(file_path):
        return "File not found"

    file_path = file_path.lower()

    # ----------------------------
    # PDF
    # ----------------------------
    if file_path.endswith(".pdf"):
        text = ""
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
            return text.strip() if text else "No text found in PDF"
        except Exception as e:
            return f"Error reading PDF: {str(e)}"

    # ----------------------------
    # WORD (DOCX)
    # ----------------------------
    elif file_path.endswith(".docx"):
        try:
            doc = docx.Document(file_path)
            text = "\n".join([para.text for para in doc.paragraphs])
            return text.strip() if text else "No text found in DOCX"
        except Exception as e:
            return f"Error reading DOCX: {str(e)}"

    # ----------------------------
    # IMAGE (EasyOCR)
    # ----------------------------
    elif file_path.endswith((".png", ".jpg", ".jpeg")):
        try:
            results = reader.readtext(file_path)
            text = " ".join([res[1] for res in results])
            return text.strip() if text else "No text detected in image"
        except Exception as e:
            return f"Error reading image: {str(e)}"

    # ----------------------------
    # TEXT FILE (BONUS SUPPORT)
    # ----------------------------
    elif file_path.endswith(".txt"):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            return f"Error reading TXT: {str(e)}"

    # ----------------------------
    # UNSUPPORTED
    # ----------------------------
    else:
        return "Unsupported file format"