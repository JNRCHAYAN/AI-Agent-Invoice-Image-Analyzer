
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from app.schemas import InvoiceResult, LineItem
from app.ocr import image_to_text, parse_invoice_text
import uvicorn
import tempfile

app = FastAPI(title="Invoice Image Analyzer")

@app.post("/analyze", response_model=InvoiceResult)
async def analyze(file: UploadFile = File(...)):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.jpg')
    content = await file.read()
    tmp.write(content); tmp.flush(); tmp.close()
    try:
        text, lines_conf = image_to_text(tmp.name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    parsed = parse_invoice_text(text, lines_conf)
    try:
        items = [LineItem(**li) for li in parsed.get('line_items', [])]
        inv = InvoiceResult(**{**parsed, "line_items": items})
    except ValidationError as ve:
        raise HTTPException(status_code=500, detail=str(ve))
    return JSONResponse(content=inv.model_dump())

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
