from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.retriever import retriever_service
from app.services.generator import generator_service

router = APIRouter()

class ChatRequest(BaseModel):
    message: str
    top_k: int = 3

@router.post("")
def chat_endpoint(request: ChatRequest):
    """
    Endpoint xử lý hội thoại RAG (Trò chuyện dựa trên tài liệu).
    - Bước 1: So khớp vector và lấy ra các ngữ cảnh liên quan (Retriever).
    - Bước 2: Gọi LLM tổng hợp câu trả lời dựa trên ngữ cảnh (Generator).
    - Bước 3: Trả về câu trả lời kèm các nguồn trích dẫn đầy đủ.
    """
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Nội dung tin nhắn không được để trống.")
        
    try:
        # 1. Truy xuất ngữ cảnh liên quan từ Vector DB
        context, raw_results = retriever_service.retrieve_context(message, top_k=request.top_k)
        
        # 2. Định dạng nguồn trích dẫn chi tiết để trả về cho Frontend hiển thị dạng thẻ (Cards)
        sources = []
        for res in raw_results:
            sources.append({
                "content": res["content"],
                "doc_name": res["metadata"].get("doc_name", "Không rõ nguồn"),
                "score": res["score"]
            })
            
        # 3. Sinh câu trả lời qua mô hình Gemini
        answer = generator_service.generate_response(message, context)
        
        return {
            "answer": answer,
            "sources": sources
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống khi xử lý hội thoại: {str(e)}")
