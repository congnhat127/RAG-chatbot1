import json
import uuid
from pathlib import Path
import numpy as np
from app.core import config
from app.services.embedding import embedding_service

class VectorStore:
    """
    CƠ SỞ DỮ LIỆU VECTOR CỤC BỘ (JSON VECTOR STORE):
    Chịu trách nhiệm lưu trữ và tìm kiếm các đoạn văn bản (chunks) dưới dạng Vector.
    - Lưu trữ dữ liệu vật lý xuống tệp JSON: 'db_persist/vector_db.json'.
    - Sử dụng thuật toán so khớp Cosine Similarity (tích vô hướng của vector đã chuẩn hóa).
    """
    def __init__(self, file_path: Path = None):
        if file_path is None:
            self.file_path = config.DB_PERSIST_DIR / "vector_db.json"
        else:
            self.file_path = file_path
            
        self.data = []
        self._load_from_disk()

    def _load_from_disk(self):
        """Đọc cơ sở dữ liệu từ tệp JSON trên ổ cứng."""
        if self.file_path.exists():
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
                print(f"✅ Đã tải thành công {len(self.data)} vector từ database cục bộ.")
            except Exception as e:
                print(f"⚠️ Không thể đọc database từ {self.file_path}. Lỗi: {e}. Khởi tạo database trống.")
                self.data = []
        else:
            self.data = []

    def _save_to_disk(self):
        """Ghi toàn bộ cơ sở dữ liệu hiện tại xuống tệp JSON."""
        try:
            # Đảm bảo thư mục lưu trữ tồn tại
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=4)
            print(f"💾 Đã lưu thành công database xuống ổ cứng (Tổng số: {len(self.data)} records).")
        except Exception as e:
            print(f"❌ Lỗi khi ghi database xuống ổ cứng: {e}")

    def add_documents(self, chunks: list[str], doc_name: str) -> None:
        """
        Nhập danh sách các chunks của một tài liệu vào database.
        - Gọi EmbeddingService để sinh vector hàng loạt (tối ưu hóa API).
        - Lưu trữ kèm metadata và ID duy nhất.
        """
        if not chunks:
            return
            
        print(f"📥 Bắt đầu nhúng và lưu trữ {len(chunks)} chunks cho tài liệu: '{doc_name}'...")
        
        # 1. Gọi nhúng hàng loạt để tiết kiệm RPM và tăng tốc
        embeddings = embedding_service.get_embeddings_batch(chunks)
        
        # 2. Tạo record và đưa vào database
        for chunk_text, vector in zip(chunks, embeddings):
            record = {
                "id": str(uuid.uuid4()),  # Tạo khóa chính ngẫu nhiên duy nhất
                "content": chunk_text,
                "embedding": vector,
                "metadata": {
                    "doc_name": doc_name
                }
            }
            self.data.append(record)
            
        # 3. Ghi lại dữ liệu xuống file
        self._save_to_disk()

    def similarity_search(self, query: str, top_k: int = 3) -> list[dict]:
        """
        Tìm kiếm các đoạn văn bản tương đồng nhất với câu hỏi.
        - Nhúng câu hỏi thành vector.
        - Tính tích vô hướng (Dot Product) của câu hỏi với từng vector trong DB.
        - Trả về danh sách Top K bản ghi giống nhất kèm điểm số tương đồng (score).
        """
        if not self.data:
            print("ℹ️ Cơ sở dữ liệu trống. Không thể thực hiện tìm kiếm.")
            return []
            
        # 1. Tạo vector nhúng cho câu hỏi
        query_vector = embedding_service.get_embedding(query)
        query_vector_np = np.array(query_vector)
        
        results = []
        
        # 2. Tính toán độ tương đồng Cosine Similarity cho từng bản ghi
        for record in self.data:
            record_vector_np = np.array(record["embedding"])
            
            # Vì vector của chúng ta đã được chuẩn hóa L2 = 1 ở tầng Embedding,
            # Cosine Similarity thực chất chỉ đơn giản là phép nhân tích vô hướng (Dot Product)
            similarity_score = float(np.dot(query_vector_np, record_vector_np))
            
            results.append({
                "content": record["content"],
                "metadata": record["metadata"],
                "score": similarity_score
            })
            
        # 3. Sắp xếp kết quả giảm dần theo điểm số (score cao nhất đứng đầu)
        results.sort(key=lambda x: x["score"], reverse=True)
        
        # 4. Trả về top K bản ghi tương đồng nhất
        return results[:top_k]

    def delete_document(self, doc_name: str) -> None:
        """Xóa toàn bộ các đoạn văn và vector của một tài liệu cụ thể."""
        initial_count = len(self.data)
        self.data = [record for record in self.data if record["metadata"].get("doc_name") != doc_name]
        removed_count = initial_count - len(self.data)
        self._save_to_disk()
        print(f"🗑️ Đã xóa tài liệu '{doc_name}' (đã xóa {removed_count} vector chunks) khỏi Vector Store.")

    def clear(self) -> None:
        """Xóa sạch cơ sở dữ liệu (xóa toàn bộ tài liệu đã lưu)."""
        self.data = []
        self._save_to_disk()
        print("🗑️ Đã xóa sạch toàn bộ cơ sở dữ liệu Vector Store.")

# Khởi tạo thực thể dùng chung cho toàn dự án
vector_store = VectorStore()
