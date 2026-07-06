import re
import hashlib
import numpy as np
import google.generativeai as genai
from app.core import config

class EmbeddingService:
    """
    DỊCH VỤ VECTOR HÓA (EMBEDDING SERVICE):
    Chịu trách nhiệm chuyển đổi các đoạn văn bản (text chunks) thành vector số thực.
    Hỗ trợ hai chế độ:
    - Online: Sử dụng mô hình 'text-embedding-004' của Google Gemini (768 chiều).
    - Offline Fallback: Sử dụng thuật toán Feature Hashing (768 chiều) nếu không có internet hoặc API Key.
    """
    def __init__(self):
        self.api_key_valid = False
        self.initialize_sdk()

    def initialize_sdk(self):
        """Khởi tạo SDK Google Gemini dựa trên API Key hiện tại."""
        if config.GEMINI_API_KEY:
            try:
                # Cấu hình API Key cho thư viện Google GenAI
                genai.configure(api_key=config.GEMINI_API_KEY)
                self.api_key_valid = True
                print("✅ Đã cấu hình thành công Google Gemini SDK cho Embedding (Chế độ ONLINE).")
            except Exception as e:
                self.api_key_valid = False
                print(f"⚠️ Không thể khởi tạo Gemini SDK. Lỗi: {e}. Chuyển sang chế độ OFFLINE.")
        else:
            self.api_key_valid = False
            print("ℹ️ Chưa cấu hình GEMINI_API_KEY. Hệ thống tự động kích hoạt chế độ OFFLINE fallback.")

    def update_api_key(self, api_key: str):
        """
        Cập nhật API Key mới khi hệ thống đang chạy (hot-reload) 
        mà không cần khởi động lại Server.
        """
        config.GEMINI_API_KEY = api_key
        self.initialize_sdk()

    def get_embedding(self, text: str) -> list[float]:
        """
        Chuyển đổi văn bản thành Vector 768 chiều.
        Tự động chọn chế độ Online (Gemini) hoặc Offline (Feature Hashing).
        """
        if not text.strip():
            # Trả về vector không nếu chuỗi rỗng
            return [0.0] * 768
            
        if self.api_key_valid:
            try:
                # Gọi API của Google Gemini để sinh vector
                result = genai.embed_content(
                    model="models/gemini-embedding-001",
                    content=text,
                    output_dimensionality=768
                )
                # Dữ liệu trả về nằm trong trường 'embedding'
                embedding = result.get('embedding', [])
                if len(embedding) == 768:
                    # Chuẩn hóa L2 cho vector online để đồng bộ với tính toán Cosine
                    arr = np.array(embedding)
                    norm = np.linalg.norm(arr)
                    if norm > 0:
                        arr = arr / norm
                    return arr.tolist()
                else:
                    print(f"⚠️ Cảnh báo: Vector từ Gemini có độ dài {len(embedding)} (Kỳ vọng 768).")
            except Exception as e:
                print(f"⚠️ Lỗi kết nối Google API ({e}). Tự động kích hoạt Offline Fallback.")
                
        # Gọi thuật toán nhúng offline nếu online thất bại hoặc chưa có key
        return self._get_offline_embedding(text)

    def get_embeddings_batch(self, texts: list[str]) -> list[list[float]]:
        """
        Chuyển đổi đồng thời một danh sách các đoạn văn bản thành danh sách các vector.
        Tối ưu hóa số lượng yêu cầu API (Batching) để tránh bị giới hạn Rate Limit (15 RPM) trên gói miễn phí.
        """
        if not texts:
            return []
            
        # Chia nhỏ danh sách thành từng cụm (batch) tối đa 100 đoạn để tránh vượt quá giới hạn payload
        batch_size = 100
        results = []
        
        for i in range(0, len(texts), batch_size):
            batch_texts = [t.strip() for t in texts[i:i + batch_size]]
            # Lọc bỏ chuỗi rỗng để tránh lỗi API
            batch_texts_clean = [t for t in batch_texts if t]
            
            if not batch_texts_clean:
                # Nếu tất cả các chuỗi trong batch đều rỗng, trả về vector 0
                results.extend([[0.0] * 768] * len(batch_texts))
                continue
                
            if self.api_key_valid:
                try:
                    # Gọi API nhúng hàng loạt của Gemini
                    response = genai.embed_content(
                        model="models/gemini-embedding-001",
                        content=batch_texts_clean,
                        output_dimensionality=768
                    )
                    # Kết quả trả về chứa danh sách các vector tương ứng
                    embeddings = response.get('embedding', [])
                    
                    # Xác thực số lượng kết quả trùng khớp
                    if len(embeddings) == len(batch_texts_clean):
                        # Chuẩn hóa L2 cho tất cả vector trong lô (batch)
                        normalized_embeddings = []
                        for emb in embeddings:
                            arr = np.array(emb)
                            norm = np.linalg.norm(arr)
                            if norm > 0:
                                arr = arr / norm
                            normalized_embeddings.append(arr.tolist())
                            
                        idx_map = 0
                        for t in batch_texts:
                            if t:
                                results.append(normalized_embeddings[idx_map])
                                idx_map += 1
                            else:
                                results.append([0.0] * 768)
                        continue
                except Exception as e:
                    print(f"⚠️ Lỗi kết nối Google API khi nhúng hàng loạt ({e}). Chuyển sang Offline Fallback.")
                    
            # Nếu API Key không hợp lệ hoặc gọi mạng bị lỗi, chuyển sang nhúng Offline từng phần tử
            for t in batch_texts:
                if t:
                    results.append(self._get_offline_embedding(t))
                else:
                    results.append([0.0] * 768)
                    
        return results

    def _get_offline_embedding(self, text: str) -> list[float]:

        """
        Thuật toán Offline Fallback: FEATURE HASHING (Hashing Trick)
        - Tạo ra vector có kích thước cố định chính xác 768 chiều.
        - Chạy hoàn toàn trên máy cục bộ, không tốn tài nguyên mạng.
        - Có tính chất nhất quán (Deterministic): Một văn bản sẽ luôn tạo ra một vector giống nhau.
        - Sử dụng chuẩn hóa L2 Normalization để sẵn sàng so khớp Cosine Similarity.
        """
        dimension = 768
        vector = np.zeros(dimension, dtype=float)
        
        # Tách chữ thành danh sách từ viết thường
        words = re.findall(r'\w+', text.lower())
        if not words:
            words = [text.strip()]
            
        for idx, word in enumerate(words):
            # Tính mã băm SHA-256 nhất quán cho từ
            hash_digest = hashlib.sha256(word.encode('utf-8')).hexdigest()
            hash_int = int(hash_digest, 16)
            
            # Xác định vị trí (index) trong mảng 768 chiều
            index = hash_int % dimension
            # Xác định dấu (+1 hoặc -1) để giảm thiểu hiện tượng xung đột mã băm (collision)
            sign = 1 if ((hash_int >> 8) % 2 == 0) else -1
            
            # Áp dụng trọng số giảm dần nhẹ theo vị trí xuất hiện của từ (tương tự như TF-IDF đơn giản)
            weight = 1.0 / (idx + 1) ** 0.5
            vector[index] += sign * weight
            
        # Chuẩn hóa Vector về độ dài L2 = 1 (L2 Normalization)
        # Cosine Similarity của 2 vector chuẩn hóa thực chất chỉ là tích vô hướng của chúng.
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        else:
            vector[0] = 1.0  # Trường hợp bất khả kháng để tránh chia cho 0
            
        return vector.tolist()

# Khởi tạo một thực thể (instance) dùng chung cho toàn hệ thống
embedding_service = EmbeddingService()
