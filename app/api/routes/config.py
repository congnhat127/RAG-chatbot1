from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.core import config
from app.services.embedding import embedding_service
from app.services.generator import generator_service

router = APIRouter()

class ConfigUpdate(BaseModel):
    api_key: str

@router.get("")
def get_config():
    """Kiểm tra trạng thái cấu hình của hệ thống (Ẩn API Key thực tế để bảo mật)."""
    return {
        "api_key_configured": bool(config.GEMINI_API_KEY),
        "embedding_mode": "ONLINE" if embedding_service.api_key_valid else "OFFLINE",
        "generator_mode": "ONLINE" if generator_service.api_key_valid else "OFFLINE"
    }

@router.post("")
def update_config(data: ConfigUpdate):
    """Cập nhật nóng API Key mới và tự động khởi tạo lại các dịch vụ Gemini."""
    api_key = data.api_key.strip()
    if not api_key:
        raise HTTPException(status_code=400, detail="API Key không được để trống.")
        
    try:
        # Cập nhật nóng API Key trong file config hệ thống
        config.GEMINI_API_KEY = api_key
        
        # Khởi chạy lại cấu hình SDK cho cả dịch vụ nhúng và sinh câu trả lời
        embedding_service.update_api_key(api_key)
        generator_service.update_api_key(api_key)
        
        return {
            "status": "success",
            "message": "Đã cập nhật và kích hoạt thành công API Key mới.",
            "embedding_mode": "ONLINE" if embedding_service.api_key_valid else "OFFLINE",
            "generator_mode": "ONLINE" if generator_service.api_key_valid else "OFFLINE"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi khi cập nhật cấu hình: {e}")
