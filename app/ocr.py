
import re
from typing import List, Dict, Any, Tuple, Optional
try:
    import easyocr
    EASYOCR_AVAILABLE = True
except Exception:
    EASYOCR_AVAILABLE = False

try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except Exception:
    TESSERACT_AVAILABLE = False

AMOUNT_RE = re.compile(r'([A-Z]{0,3}\$|€|£)?\s?([0-9]{1,3}(?:[.,][0-9]{3})*(?:[.,][0-9]{2})?)')
INVOICE_NO_RE = re.compile(r'(?i)invoice\s*#?:?\s*([A-Z0-9-]+)')
DATE_RE = re.compile(r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b')

def image_to_text(image_path: str) -> Tuple[str, List[Tuple[str, float]]]:
    text = ""
    lines_conf = []
    if EASYOCR_AVAILABLE:
        reader = easyocr.Reader(['en'], gpu=False)
        res = reader.readtext(image_path, detail=1)
        parts = []
        for (bbox, t, conf) in res:
            parts.append(t)
            lines_conf.append((t, float(conf)/100.0 if conf else None))
        text = "\n".join(parts)
        return text, lines_conf
    if TESSERACT_AVAILABLE:
        im = Image.open(image_path)
        text = pytesseract.image_to_string(im)
        for ln in text.splitlines():
            if ln.strip():
                lines_conf.append((ln.strip(), None))
        return text, lines_conf
    raise RuntimeError("No OCR backend available. Install easyocr or pytesseract.")

def parse_invoice_text(text: str, lines_conf: Optional[List[Tuple[str, float]]] = None) -> Dict[str, Any]:
    lc = lines_conf or []
    vendor = next((ln.strip() for ln in text.splitlines() if ln.strip()), None)
    inv_no_match = INVOICE_NO_RE.search(text)
    inv_no = inv_no_match.group(1) if inv_no_match else None
    date_match = DATE_RE.search(text)
    date = date_match.group(1) if date_match else None

    total = subtotal = tax = currency = None
    amounts = []
    for ln in text.splitlines():
        for m in AMOUNT_RE.finditer(ln):
            val = float(m.group(2).replace(',', '').replace(' ', '').replace('€', '').replace('$', ''))
            amounts.append(val)
    if amounts:
        total = max(amounts)

    line_items = [{"description": ln.strip(), "amount": float(m.group(2).replace(',', ''))}
                  for ln in text.splitlines() if (m := AMOUNT_RE.search(ln))]

    return {
        "vendor": vendor,
        "invoice_number": inv_no,
        "invoice_date": date,
        "currency": currency,
        "subtotal": subtotal,
        "tax": tax,
        "total": total,
        "line_items": line_items,
        "confidences": {"ocr_lines": lc}
    }
