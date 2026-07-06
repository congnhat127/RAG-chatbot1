import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.core import config
from app.services.document_parser import parse_file, chunk_text
from app.storage.vector_store import vector_store

router = APIRouter()

@router.post("/upload")
def upload_document(file: UploadFile = File(...)):
    """Tải lên tài liệu mới, tự động parse, chunk, nhúng vector và lưu trữ."""
    file_path = config.DATA_DIR / file.filename
    suffix = Path(file.filename).suffix.lower()
    
    # 1. Kiểm tra định dạng tệp tin
    if suffix not in [".txt", ".md", ".pdf", ".docx"]:
        raise HTTPException(
            status_code=400, 
            detail="Định dạng file không được hỗ trợ. Chỉ hỗ trợ .txt, .md, .pdf, .docx"
        )
        
    try:
        # 2. Ghi tệp tin tạm thời vào thư mục data
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # 3. Trích xuất văn bản từ tệp tin
        raw_text = parse_file(file_path)
        if not raw_text.strip():
            raise ValueError("Tài liệu trống hoặc không chứa văn bản có thể trích xuất.")
            
        # 4. Chia nhỏ văn bản (Recursive Chunking)
        chunks = chunk_text(
            raw_text,
            chunk_size=config.DEFAULT_CHUNK_SIZE,
            chunk_overlap=config.DEFAULT_CHUNK_OVERLAP,
            doc_name=file.filename
        )
        
        # 5. Lưu các đoạn văn bản kèm Vector vào Vector Store
        vector_store.add_documents(chunks, doc_name=file.filename)
        
        return {
            "status": "success",
            "filename": file.filename,
            "chunks_created": len(chunks),
            "message": f"Nạp và xử lý tài liệu '{file.filename}' thành công."
        }
        
    except Exception as e:
        # Dọn dẹp tệp tin rác nếu quá trình xử lý bị lỗi giữa chừng
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống khi xử lý tệp: {str(e)}")

@router.get("")
def list_documents():
    """Liệt kê danh sách các tài liệu hiện có trong Vector Store."""
    # Lấy ra danh sách các tên file duy nhất (unique list)
    doc_names = list(set([item["metadata"]["doc_name"] for item in vector_store.data]))
    return {"documents": doc_names}

@router.delete("/clear")
def clear_database():
    """Xóa sạch toàn bộ tài liệu trong DB và các file lưu tạm trên đĩa."""
    try:
        # Xóa dữ liệu vector store
        vector_store.clear()
        
        # Xóa các file lưu tạm trong thư mục data/
        for file in config.DATA_DIR.iterdir():
            if file.is_file():
                file.unlink()
                
        return {
            "status": "success", 
            "message": "Đã xóa sạch cơ sở dữ liệu Vector và các tệp tài liệu lưu tạm."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi dọn dẹp hệ thống: {str(e)}")

@router.delete("/{filename}")
def delete_document(filename: str):
    """Xóa một tài liệu cụ thể khỏi DB và các file lưu tạm trên đĩa."""
    try:
        # 1. Xóa trong Vector Store
        vector_store.delete_document(filename)
        
        # 2. Xóa tệp vật lý trên ổ cứng nếu tồn tại
        file_path = config.DATA_DIR / filename
        if file_path.exists() and file_path.is_file():
            file_path.unlink()
            
        return {
            "status": "success",
            "message": f"Đã xóa tài liệu '{filename}' thành công khỏi hệ thống."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi xóa tài liệu '{filename}': {str(e)}")
