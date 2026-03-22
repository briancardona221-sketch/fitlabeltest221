"""
OCR Engine for FitLabel
Extracts text from nutrition label images using Tesseract OCR.

To swap OCR backends later (e.g., Google Vision, AWS Textract),
implement a new function with the same signature and update the import in app.py.
"""

import os
import re

try:
    import pytesseract
    from PIL import Image, ImageFilter, ImageEnhance
    TESSERACT_AVAILABLE = True
    pytesseract.pytesseract.tesseract_cmd = r"C:/Program Files/Tesseract-OCR/tesseract.exe"
except ImportError:
    TESSERACT_AVAILABLE = False


def preprocess_image(image_path: str) -> "Image.Image":
    """
    Preprocess image to improve OCR accuracy on nutrition labels.
    - Convert to grayscale
    - Increase contrast
    - Sharpen
    - Scale up small images
    """
    img = Image.open(image_path)

    # Scale up small images
    min_dimension = 1000
    if min(img.size) < min_dimension:
        scale = min_dimension / min(img.size)
        new_size = (int(img.width * scale), int(img.height * scale))
        img = img.resize(new_size, Image.LANCZOS)

    # Convert to grayscale
    img = img.convert("L")

    # Increase contrast
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.0)

    # Sharpen
    img = img.filter(ImageFilter.SHARPEN)

    return img


def extract_text_from_image(image_path: str) -> str:
    """
    Extract text from a nutrition label image.

    Args:
        image_path: Path to the image file.

    Returns:
        Extracted text as a string.
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    if not TESSERACT_AVAILABLE:
        return _fallback_extract(image_path)

    try:
        img = preprocess_image(image_path)

        # Tesseract config tuned for nutrition labels
        custom_config = r"--oem 3 --psm 6"
        text = pytesseract.image_to_string(img, config=custom_config)

        # Clean up OCR artifacts
        text = _clean_ocr_text(text)
        return text

    except Exception as e:
        print(f"[OCR Error] {e}")
        return _fallback_extract(image_path)


def _clean_ocr_text(text: str) -> str:
    """Clean common OCR artifacts from extracted text."""
    # Normalize whitespace
    text = re.sub(r"[ \t]+", " ", text)
    # Remove lines that are just noise (single chars, symbols)
    lines = text.split("\n")
    cleaned = []
    for line in lines:
        stripped = line.strip()
        if len(stripped) > 1 or stripped.isalnum():
            cleaned.append(stripped)
    return "\n".join(cleaned)


def _fallback_extract(image_path: str) -> str:
    """
    Fallback when Tesseract is not installed.
    Returns a demo string so the app can still be tested.
    """
    print("[OCR] Tesseract not available. Using demo fallback.")
    return (
        "Nutrition Facts\n"
        "Serving Size 1 cup (228g)\n"
        "Servings Per Container 2\n"
        "Amount Per Serving\n"
        "Calories 250  Calories from Fat 110\n"
        "Total Fat 12g\n"
        "Saturated Fat 3g\n"
        "Trans Fat 1.5g\n"
        "Cholesterol 30mg\n"
        "Sodium 470mg\n"
        "Total Carbohydrate 31g\n"
        "Dietary Fiber 0g\n"
        "Sugars 5g\n"
        "Protein 5g\n"
        "Ingredients: Enriched flour (wheat flour, niacin, reduced iron, "
        "thiamine mononitrate, riboflavin, folic acid), water, sugar, "
        "soybean oil, milk, eggs, butter, salt, yeast, soy lecithin, "
        "natural flavors, casein, whey, peanut oil, tree nuts (almonds, cashews), "
        "shellfish extract, sesame seeds, sulfites."
    )
