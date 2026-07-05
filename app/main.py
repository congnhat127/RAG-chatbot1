from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
from app.api.router import api_router

app = FastAPI(
    title="Modular RAG Chatbot API",
    description="Hệ thống RAG Chatbot đa tài liệu sử dụng Google Gemini API.",
    version="1.0.0"
)

# 1. CẤU HÌNH TRUY CẬP CHÉO CỔNG - CORS (Cross-Origin Resource Sharing)
# Cho phép các ứng dụng khách (như giao diện trình duyệt) gọi API chéo cổng khi chạy local
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Trong môi trường phát triển, cho phép gọi từ mọi nguồn
    allow_credentials=True,
    allow_methods=["*"],  # Hỗ trợ mọi phương thức HTTP (GET, POST, DELETE, v.v.)
    allow_headers=["*"],  # Cho phép tất cả các Header gửi kèm
)

# 2. ĐĂNG KÝ HỆ THỐNG ROUTER API
app.include_router(api_router, prefix="/api")

# 3. CẤU HÌNH PHỤC VỤ TỆP TIN GIAO DIỆN TĨNH (CSS, JS, HTML)
BASE_DIR = Path(__file__).resolve().parent
static_dir = BASE_DIR / "static"
templates_dir = BASE_DIR / "templates"

# Tự động tạo thư mục tĩnh nếu chưa có
static_dir.mkdir(parents=True, exist_ok=True)
templates_dir.mkdir(parents=True, exist_ok=True)

# Mount thư mục static để trình duyệt có thể truy cập CSS/JS
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

@app.get("/")
def read_root():
    """Trả về trang giao diện điều khiển chính của RAG Chatbot."""
    index_file = templates_dir / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {
        "status": "success",
        "message": "Modular RAG Chatbot API đang hoạt động. Giao diện chính chưa được khởi tạo tại app/templates/index.html.",
        "api_documentation": "/docs"  # Cung cấp link tới Swagger UI của FastAPI
    }
