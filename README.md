# RAG Chatbot Studio

Dự án RAG Chatbot cơ bản xây dựng bằng **FastAPI** (Backend) và **HTML/CSS/JS** (Frontend).

## 🚀 Tính năng nổi bật
*   **Không cần cài đặt DB phức tạp:** Sử dụng Vector Store tự viết trên bộ nhớ RAM (In-Memory) giúp bạn hiểu rõ bản chất toán học của RAG (Cosine Similarity).
*   **Hoạt động 2 Chế độ (Dual Mode):**
    *   **Online Mode (Khuyên dùng):** Sử dụng Google Gemini API để tạo Vector Embeddings ngữ nghĩa chất lượng cao và sinh câu trả lời tự nhiên.
    *   **Offline Mode (Demo):** Sử dụng thuật toán Hashing Vectorizer nội bộ để tìm kiếm tài liệu từ khóa và hiển thị các đoạn văn bản tương quan mà không cần API Key.
*   **Hỗ trợ đa định dạng:** Nạp tài liệu dạng `.txt`, `.md`, `.pdf`.
*   **Giao diện Dark Mode cao cấp:** Trải nghiệm chat hiện đại với hiệu ứng Glassmorphism và xem trực quan ngữ cảnh (Context) được tra cứu.

---

## 🛠️ Hướng dẫn cài đặt và khởi chạy

Môi trường Python 3.11+ và các thư viện cần thiết đã được khởi tạo trong thư mục `venv`. Bạn chỉ cần thực hiện các bước sau:

### 1. Khởi chạy FastAPI Server

Mở PowerShell tại thư mục dự án và chạy lệnh sau để bật server:

```powershell
.\venv\Scripts\python -m uvicorn app.main:app --reload
```

Server sẽ khởi chạy tại địa chỉ: **[http://127.0.0.1:8000](http://127.0.0.1:8000)**

### 2. Sử dụng API Key
Bạn có hai cách để cấu hình Google Gemini API Key:
1.  Mở file `.env` ở thư mục gốc và dán API Key vào: `GEMINI_API_KEY=AIzaSy...` sau đó khởi động lại server.
2.  Nhập trực tiếp API Key trên giao diện web (Thanh bên trái) và bấm **Lưu Cấu Hình**.

---

## 📂 Cấu trúc thư mục

*   `app/main.py`: Khởi tạo server FastAPI và các routes API.
*   `app/core/rag_engine.py`: Xử lý logic Vector Store, so khớp Cosine Similarity và sinh câu trả lời AI.
*   `app/core/document_parser.py`: Trích xuất chữ từ TXT, MD, PDF và thuật toán chia nhỏ văn bản (Chunking).
*   `app/templates/index.html`: Giao diện chat và quản lý tài liệu.
*   `data/`: Thư mục lưu trữ tạm thời các file bạn đã tải lên.
