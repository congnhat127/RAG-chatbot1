import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Đảm bảo console luôn in được tiếng Việt UTF-8 và Emoji trên Windows
if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass


# ==========================================
# 1. ĐỊNH NGHĨA ĐƯỜNG DẪN THƯ MỤC GỐC
# ==========================================
# Thư mục chứa file này là: app/core
# .parent lấy thư mục cha: app
# .parent tiếp theo lấy thư mục cha của app: Thư mục gốc của dự án (RAG-chatbot1)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ==========================================
# 2. NẠP CÁC BIẾN MÔI TRƯỜNG TỪ FILE .env
# ==========================================
# Đọc file .env tại thư mục gốc và nạp các biến vào hệ thống
load_dotenv(BASE_DIR / ".env")

# Lấy khóa API Gemini từ biến môi trường. Nếu không có sẽ mặc định là chuỗi rỗng
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# ==========================================
# 3. CẤU HÌNH CẮT NHỎ VĂN BẢN (CHUNK CONFIG)
# ==========================================
# Kích thước tối đa của mỗi đoạn văn (tính theo số ký tự)
DEFAULT_CHUNK_SIZE = 500
# Số lượng ký tự chồng lấn (gối đầu) giữa hai đoạn văn cạnh nhau để giữ ngữ cảnh
DEFAULT_CHUNK_OVERLAP = 50

# ==========================================
# 4. ĐỊNH NGHĨA CÁC THƯ MỤC LƯU TRỮ DỮ LIỆU
# ==========================================
# Thư mục lưu tạm các tài liệu tải lên
DATA_DIR = BASE_DIR / "data"
# Thư mục dùng để lưu trữ cơ sở dữ liệu Vector Store vật lý xuống ổ cứng
DB_PERSIST_DIR = BASE_DIR / "app" / "storage" / "db_persist"

# Tự động tạo các thư mục này nếu chúng chưa tồn tại trên ổ cứng máy tính
# parents=True: Tạo cả các thư mục cha nếu chưa có
# exist_ok=True: Không báo lỗi nếu thư mục đã tồn tại
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PERSIST_DIR.mkdir(parents=True, exist_ok=True)
