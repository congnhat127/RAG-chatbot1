from fastapi import APIRouter
from app.api.routes import chat, documents, config

api_router = APIRouter()

# Đăng ký các nhóm API con vào bộ định tuyến chung
api_router.include_router(chat.router, prefix="/chat", tags=["Trò chuyện (Chat)"])
api_router.include_router(documents.router, prefix="/documents", tags=["Tài liệu (Documents)"])
api_router.include_router(config.router, prefix="/config", tags=["Cấu hình (Configuration)"])
