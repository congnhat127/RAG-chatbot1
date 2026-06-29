import shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.core import config
from app.core.rag_engine import RAGEngine

app = FastAPI(title="RAG Chatbot Basic")

# Allow CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize RAG Engine
rag_engine = RAGEngine()

# Request models
class QueryRequest(BaseModel):
    question: str
    top_k: int = 3

class SettingsRequest(BaseModel):
    api_key: str

@app.get("/", response_class=HTMLResponse)
def read_root():
    """Serves the main application UI."""
    template_path = Path(__file__).parent / "templates" / "index.html"
    if not template_path.exists():
        raise HTTPException(status_code=404, detail="Frontend template not found.")
    with open(template_path, "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """Uploads a document, parses, chunks, and indexes it."""
    suffix = Path(file.filename).suffix.lower()
    if suffix not in [".txt", ".md", ".pdf"]:
        raise HTTPException(
            status_code=400, 
            detail="Unsupported file format. Please upload .txt, .md, or .pdf files."
        )
    
    # Save the file to the data directory
    file_path = config.DATA_DIR / file.filename
    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Add to RAG Engine
        doc_info = rag_engine.add_document(file_path)
        return {"status": "success", "message": f"Successfully indexed {file.filename}", "data": doc_info}
        
    except Exception as e:
        # Clean up if file was created
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")

@app.post("/api/chat")
def chat(request: QueryRequest):
    """Answers a question based on retrieved document contexts."""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    
    try:
        result = rag_engine.query(request.question, top_k=request.top_k)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.get("/api/documents")
def list_documents():
    """Returns list of all parsed documents."""
    return rag_engine.get_documents()

@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str):
    """Deletes a document from the index."""
    try:
        # Find the file in DATA_DIR to delete it from disk too
        all_docs = rag_engine.get_documents()
        doc_filename = None
        for d in all_docs:
            if d["id"] == doc_id:
                doc_filename = d["filename"]
                break
                
        rag_engine.delete_document(doc_id)
        
        if doc_filename:
            disk_path = config.DATA_DIR / doc_filename
            if disk_path.exists():
                disk_path.unlink()
                
        return {"status": "success", "message": f"Deleted document {doc_id}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(e)}")

@app.post("/api/settings")
def update_settings(request: SettingsRequest):
    """Updates the Gemini API Key at runtime."""
    api_key = request.api_key.strip()
    rag_engine.update_api_key(api_key)
    
    status = "configured" if rag_engine.api_key_valid else "invalid"
    return {
        "status": "success", 
        "api_key_status": status,
        "message": "API key updated successfully." if rag_engine.api_key_valid else "API Key is empty or invalid."
    }

@app.get("/api/status")
def get_status():
    """Checks the server status and API Key configuration."""
    return {
        "server": "running",
        "api_key_configured": rag_engine.api_key_valid,
        "api_key_source": "environment" if os.getenv("GEMINI_API_KEY") else "runtime_or_empty"
    }
