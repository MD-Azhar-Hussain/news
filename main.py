from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import fitz  # PyMuPDF
from ai_engine import process_document

app = FastAPI(title="UPSC Intelligence Hub API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"status": "ok", "message": "UPSC Intelligence Hub API is running"}

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    try:
        content = await file.read()
        doc = fitz.open(stream=content, filetype="pdf")
        # Try text extraction first
        text = ""
        for page in doc:
            text += page.get_text()
        
        # If text is very short or empty, it's likely a scanned image
        # We pass both: the text (if any) and the raw bytes for Multimodal OCR
        result = process_document(text=text, pdf_bytes=content)
        
        doc.close()

        # If the AI returned an error dict, pass it through with a 500 status
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=500, detail=result.get("details", result["error"]))

        return {
            "filename": file.filename,
            "page_count": len(doc) if not doc.is_closed else "N/A",
            "articles": result
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
