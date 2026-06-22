import os
import pandas as pd
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("document_extractor")

# Lazy imports for robust execution if libraries are missing
try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logger.warning("PyMuPDF (fitz) is not installed. PDF text extraction will fall back.")

try:
    import docx
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logger.warning("python-docx is not installed. Word document extraction will fall back.")

def extract_text_from_pdf(file_path: str) -> str:
    """Extracts text from a PDF file using PyMuPDF."""
    if not PYMUPDF_AVAILABLE:
        return f"[Error: PyMuPDF not available to parse PDF {os.path.basename(file_path)}]"
    
    try:
        doc = fitz.open(file_path)
        text = ""
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            text += page.get_text()
        return text
    except Exception as e:
        logger.error(f"Error extracting PDF: {str(e)}")
        return f"[Extraction Error: {str(e)}]"

def extract_text_from_docx(file_path: str) -> str:
    """Extracts text from a DOCX file using python-docx."""
    if not DOCX_AVAILABLE:
        return f"[Error: python-docx not available to parse DOCX {os.path.basename(file_path)}]"
    
    try:
        doc = docx.Document(file_path)
        full_text = []
        for para in doc.paragraphs:
            full_text.append(para.text)
        return "\n".join(full_text)
    except Exception as e:
        logger.error(f"Error extracting DOCX: {str(e)}")
        return f"[Extraction Error: {str(e)}]"

def extract_text_from_excel(file_path: str) -> str:
    """Converts Excel sheets into structured text formatting."""
    try:
        xl = pd.ExcelFile(file_path)
        sheet_texts = []
        for sheet_name in xl.sheet_names:
            df = xl.parse(sheet_name)
            sheet_texts.append(f"Sheet: {sheet_name}\n" + df.to_csv(index=False))
        return "\n\n".join(sheet_texts)
    except Exception as e:
        logger.error(f"Error extracting Excel: {str(e)}")
        return f"[Extraction Error: {str(e)}]"

def extract_text_from_csv(file_path: str) -> str:
    """Converts CSV file into text representation."""
    try:
        df = pd.read_csv(file_path)
        return df.to_csv(index=False)
    except Exception as e:
        logger.error(f"Error extracting CSV: {str(e)}")
        return f"[Extraction Error: {str(e)}]"

def extract_document(file_path: str) -> dict:
    """
    Main extraction interface. Returns a dictionary containing:
    - filename
    - file_type
    - content (extracted text)
    - metadata (size, paths)
    """
    filename = os.path.basename(file_path)
    _, ext = os.path.splitext(filename)
    file_type = ext.lower().replace(".", "")
    
    content = ""
    status = "completed"
    
    if file_type == "pdf":
        content = extract_text_from_pdf(file_path)
    elif file_type == "docx":
        content = extract_text_from_docx(file_path)
    elif file_type in ["xlsx", "xls"]:
        content = extract_text_from_excel(file_path)
    elif file_type == "csv":
        content = extract_text_from_csv(file_path)
    elif file_type in ["txt", "log", "sop", "json"]:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except Exception as e:
            content = f"[Extraction Error: {str(e)}]"
            status = "failed"
    else:
        content = f"[Unsupported file type: {file_type}]"
        status = "failed"
        
    return {
        "filename": filename,
        "file_type": file_type,
        "file_path": file_path,
        "file_size": os.path.getsize(file_path) if os.path.exists(file_path) else 0,
        "content": content,
        "status": status,
        "metadata": {
            "char_count": len(content),
            "word_count": len(content.split()) if content else 0
        }
    }

if __name__ == "__main__":
    # Test execution
    test_file = "../../datasets/equipment_master.csv"
    if os.path.exists(test_file):
        res = extract_document(test_file)
        print(f"Extracted {res['filename']} - Words: {res['metadata']['word_count']}")
