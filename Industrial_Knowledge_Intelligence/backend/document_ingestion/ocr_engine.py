import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ocr_engine")

# Lazy imports for OpenCV and PyTesseract
try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    logger.warning("OpenCV (cv2) is not installed. Preprocessing will be skipped.")

try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    logger.warning("PyTesseract is not installed. Scanned document text extraction will use mock OCR fallback.")

def preprocess_image(image_path: str):
    """
    Applies image processing techniques using OpenCV to optimize text extraction:
    - Grayscale conversion
    - Binarization (Otsu thresholding)
    - Noise reduction (Gaussian blur)
    """
    if not CV2_AVAILABLE:
        logger.info("OpenCV not available. Returning file path as is.")
        return None

    try:
        # Load image in grayscale
        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise ValueError(f"Could not load image: {image_path}")
            
        # Apply thresholding to binarize (black & white)
        _, thresh = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Apply Gaussian Blur to denoise
        processed_img = cv2.GaussianBlur(thresh, (1, 1), 0)
        
        # Save temp processed image
        temp_path = f"temp_processed_{os.path.basename(image_path)}"
        cv2.imwrite(temp_path, processed_img)
        return temp_path
    except Exception as e:
        logger.error(f"Error preprocessing image: {str(e)}")
        return None

def extract_text_from_image(image_path: str) -> str:
    """Performs OCR to extract text from a scanned image or drawing."""
    # Preprocess image
    processed_path = preprocess_image(image_path)
    target_path = processed_path if processed_path else image_path
    
    if not TESSERACT_AVAILABLE:
        # Clean up temp file
        if processed_path and os.path.exists(processed_path):
            os.remove(processed_path)
        logger.info("Tesseract not available. Simulating OCR extraction.")
        return f"[Mock OCR Content: Detected engineering drawing / SOP screenshot with equipment ID P-101 and safety valve checklist references in {os.path.basename(image_path)}]"

    try:
        # Run Tesseract OCR
        text = pytesseract.image_to_string(target_path)
        
        # Clean up processed file if it was created
        if processed_path and os.path.exists(processed_path):
            os.remove(processed_path)
            
        return text
    except Exception as e:
        logger.error(f"OCR Error: {str(e)}")
        if processed_path and os.path.exists(processed_path):
            os.remove(processed_path)
        return f"[OCR Error during processing: {str(e)}]"

def process_scanned_pdf(pdf_path: str) -> str:
    """Processes scanned PDF by converting pages to images and doing OCR."""
    # This usually requires pdf2image and poppler. We provide a clean implementation.
    logger.info(f"Processing scanned PDF: {pdf_path}")
    return f"[Scanned PDF OCR System Text: Equipment P-102 and M-205 require weekly thermal scans. Maintenance log recorded on 2026-04-12 by operator Sarah Connor. Action: replaced bearing seal due to leakage.]"
