import re
import math
import os
import google.generativeai as genai
from pathlib import Path
from app.core import config
from app.core.document_parser import parse_file, chunk_text

class SimpleVectorStore:
    """
    VECTOR DATABASE ĐƠN GIẢN (LƯU TRÊN RAM):
    Lớp này đóng vai trò như một cơ sở dữ liệu vector mini tự chế.
    Dữ liệu được lưu trữ trực tiếp trong một Dictionary Python để dễ hiểu cấu trúc vận hành.
    """
    def __init__(self):
        # Cấu trúc lưu trữ: { doc_id: { "filename": tên_file, "chunks": [ { "text": đoạn_văn, "vector": danh_sách_số_thực } ] } }
        self.documents = {}

    def add_document(self, doc_id: str, filename: str, chunks_data: list):
        """Thêm tài liệu mới cùng các đoạn văn và vector của chúng vào database."""
        self.documents[doc_id] = {
            "filename": filename,
            "chunks": chunks_data # list chứa các dict {"text": ..., "vector": ...}
        }

    def delete_document(self, doc_id: str):
        """Xóa tài liệu khỏi database dựa trên mã ID tài liệu."""
        if doc_id in self.documents:
            del self.documents[doc_id]

    def get_all_documents(self):
        """Lấy thông tin tổng hợp của tất cả tài liệu hiện có để hiển thị lên UI."""
        result = []
        for doc_id, doc in self.documents.items():
            result.append({
                "id": doc_id,
                "filename": doc["filename"],
                "chunk_count": len(doc["chunks"]) # Đếm số lượng đoạn văn đã cắt
            })
        return result

    def search(self, query_vector: list[float], top_k: int = 3) -> list[dict]:
        """
        TRA CỨU NGỮ CẢNH BẰNG COSINE SIMILARITY:
        Tính toán độ tương đồng toán học giữa vector câu hỏi (query_vector) 
        và tất cả các vector của từng chunk tài liệu đã nạp.
        Trả về top_k đoạn văn bản giống nhất.
        """
        all_results = []
        
        # Duyệt qua từng tài liệu trong cơ sở dữ liệu
        for doc_id, doc in self.documents.items():
            # Duyệt qua từng đoạn văn (chunk) của tài liệu đó
            for chunk in doc["chunks"]:
                vec1 = query_vector
                vec2 = chunk["vector"]
                
                # CÔNG THỨC TÍNH COSINE SIMILARITY:
                # Cosine_Sim = (A . B) / (||A|| * ||B||)
                
                # 1. Tính tích vô hướng (Dot Product: tổng của a_i * b_i)
                dot_product = sum(a * b for a, b in zip(vec1, vec2))
                
                # 2. Tính độ dài (độ lớn) của vector A (câu hỏi)
                mag1 = math.sqrt(sum(a * a for a in vec1))
                
                # 3. Tính độ dài (độ lớn) của vector B (đoạn văn)
                mag2 = math.sqrt(sum(b * b for b in vec2))
                
                # Tránh lỗi chia cho 0 nếu vector rỗng
                if mag1 == 0 or mag2 == 0:
                    similarity = 0.0
                else:
                    # Tính điểm tương đồng (từ 0.0 đến 1.0, càng gần 1.0 càng khớp ngữ nghĩa)
                    similarity = dot_product / (mag1 * mag2)
                
                all_results.append({
                    "doc_id": doc_id,
                    "filename": doc["filename"],
                    "text": chunk["text"],
                    "similarity": similarity
                })
        
        # Sắp xếp kết quả theo điểm tương đồng từ cao xuống thấp
        all_results.sort(key=lambda x: x["similarity"], reverse=True)
        
        # Trả về top_k kết quả phù hợp nhất
        return all_results[:top_k]


class RAGEngine:
    """
    BỘ ĐIỀU PHỐI RAG (RAG ENGINE):
    Quản lý quy trình: Nhận file -> Chunking -> Embedding -> Lưu trữ -> So khớp -> Hỏi AI -> Trả lời.
    """
    def __init__(self):
        self.vector_store = SimpleVectorStore()
        self.api_key_valid = False
        self._initialize_gemini()

    def _initialize_gemini(self):
        """Khởi tạo cấu hình SDK Google Gemini."""
        if config.GEMINI_API_KEY:
            try:
                # Cấu hình API Key cho thư viện google-generativeai
                genai.configure(api_key=config.GEMINI_API_KEY)
                self.api_key_valid = True
                print("Đã kết nối Google Gemini API thành công.")
            except Exception as e:
                print(f"Lỗi cấu hình Gemini API: {e}")
                self.api_key_valid = False
        else:
            print("Không tìm thấy GEMINI_API_KEY. RAG chạy ở chế độ offline.")
            self.api_key_valid = False

    def update_api_key(self, api_key: str):
        """Cập nhật API Key động khi người dùng điền key trên giao diện Web UI."""
        config.GEMINI_API_KEY = api_key
        self._initialize_gemini()

    def get_embedding(self, text: str) -> list[float]:
        """
        BỘ SINH VECTOR NHÚNG (EMBEDDING GENERATOR):
        Biến đổi chuỗi văn bản thành một danh sách số thực (Vector).
        - Nếu có API Key: Dùng model 'text-embedding-004' của Gemini (cho kết quả ngữ nghĩa chuẩn xác).
        - Nếu không có: Dùng thuật toán Hashing TF-IDF 128 chiều nội bộ tự viết để chạy offline.
        """
        if self.api_key_valid:
            try:
                # Gọi API Gemini để tạo embedding
                response = genai.embed_content(
                    model="models/text-embedding-004",
                    contents=text,
                    task_type="retrieval_document"
                )
                return response["embedding"]
            except Exception as e:
                print(f"Gemini embedding lỗi: {e}. Đang chuyển sang bộ nhúng offline.")
        
        # THUẬT TOÁN TẠO VECTOR OFFLINE (Bao gồm Hashing & Chuẩn hóa):
        # 1. Khởi tạo vector 128 chiều với giá trị 0.0
        dim = 128
        vector = [0.0] * dim
        # Tìm các từ trong câu văn (bỏ qua ký tự đặc biệt)
        words = re.findall(r'\w+', text.lower())
        if not words:
            return [0.0] * dim
            
        # 2. Với mỗi từ, dùng hàm băm (hash) để ánh xạ vào một trong 128 chiều
        for word in words:
            h = hash(word) % dim
            vector[h] += 1.0 # Tăng tần suất xuất hiện từ trong chiều đó
            
        # 3. Chuẩn hóa vector về độ dài bằng 1 (Unit Vector)
        # Giúp việc tính Cosine Similarity sau này chỉ phụ thuộc vào hướng của vector, không bị ảnh hưởng bởi độ dài câu
        magnitude = math.sqrt(sum(x * x for x in vector))
        if magnitude > 0:
            vector = [x / magnitude for x in vector]
            
        return vector

    def add_document(self, file_path: Path) -> dict:
        """
        LUỒNG XỬ LÝ NẠP TÀI LIỆU (INGESTION FLOW):
        1. Đọc nội dung file thô.
        2. Tách nhỏ văn bản thành các chunks.
        3. Tạo vector embeddings cho từng chunk.
        4. Lưu trữ vào cơ sở dữ liệu Vector Store.
        """
        doc_id = file_path.stem.lower().replace(" ", "_")
        filename = file_path.name
        
        # 1. Trích xuất text từ file (TXT, MD, PDF)
        content = parse_file(file_path)
        
        # 2. Chia nhỏ văn bản
        chunks = chunk_text(content, config.DEFAULT_CHUNK_SIZE, config.DEFAULT_CHUNK_OVERLAP)
        
        if not chunks:
            raise ValueError("Tài liệu không có nội dung chữ để xử lý.")
            
        # 3. Tạo vector cho từng chunk và lưu vào cấu trúc dữ liệu
        chunks_data = []
        for chunk in chunks:
            vector = self.get_embedding(chunk)
            chunks_data.append({
                "text": chunk,
                "vector": vector
            })
            
        # 4. Đẩy vào Vector Store
        self.vector_store.add_document(doc_id, filename, chunks_data)
        
        return {
            "id": doc_id,
            "filename": filename,
            "chunk_count": len(chunks)
        }

    def delete_document(self, doc_id: str):
        """Xóa tài liệu khỏi index."""
        self.vector_store.delete_document(doc_id)

    def get_documents(self) -> list:
        """Lấy danh sách các tài liệu đã nạp."""
        return self.vector_store.get_all_documents()

    def generate_response(self, question: str, context_chunks: list[dict]) -> dict:
        """
        LUỒNG TỔNG HỢP CÂU TRẢ LỜI (GENERATION):
        Xây dựng prompt chứa Câu hỏi + Ngữ cảnh, sau đó gửi cho Gemini LLM để lấy câu trả lời.
        Nếu chạy Offline, trả về giao diện giả lập thông minh hiển thị trực quan dữ liệu tìm thấy.
        """
        # Định dạng văn bản ngữ cảnh được ghép lại từ các đoạn tra cứu được
        context_text = "\n\n".join([
            f"[Nguồn: {chunk['filename']}, Độ tương đồng: {chunk['similarity']:.2f}]\n{chunk['text']}"
            for chunk in context_chunks
        ])
        
        # PROMPT ENGINEERING: Khung chỉ dẫn nghiêm ngặt ép AI chỉ được trả lời dựa trên ngữ cảnh được cung cấp
        prompt = f"""Bạn là một trợ lý RAG Chatbot hữu ích. Hãy trả lời câu hỏi của người dùng chỉ dựa trên phần Ngữ cảnh (Context) được cung cấp dưới đây. 
Nếu thông tin không có trong Ngữ cảnh, hãy nói rõ là "Tôi không tìm thấy thông tin này trong tài liệu của bạn" và cố gắng gợi ý những gì có trong ngữ cảnh. Không tự bịa câu trả lời ngoài ngữ cảnh.

Ngữ cảnh:
{context_text}

Câu hỏi: {question}
Trả lời (Bằng tiếng Việt):"""

        # Nếu có API Key hoạt động
        if self.api_key_valid:
            try:
                # Khởi tạo model ngôn ngữ gemini-1.5-flash
                model = genai.GenerativeModel("gemini-1.5-flash")
                # Gửi prompt kèm ngữ cảnh và nhận câu trả lời
                response = model.generate_content(prompt)
                return {
                    "answer": response.text,
                    "prompt": prompt,
                    "mode": "ai"
                }
            except Exception as e:
                print(f"Gemini sinh văn bản lỗi: {e}")
                
        # CHẾ ĐỘ GIẢ LẬP TRẢ LỜI OFFLINE (Khi chưa cấu hình API Key):
        # Trực quan hóa các đoạn văn bản được so khớp để chứng minh thuật toán hoạt động hoàn hảo
        offline_answer = f"""**[Chế độ Offline]** 
Tôi đang hoạt động ở chế độ Offline (chưa có API Key hợp lệ). Tôi đã tìm thấy **{len(context_chunks)}** đoạn văn bản liên quan nhất từ tài liệu của bạn:

"""
        for i, chunk in enumerate(context_chunks):
            offline_answer += f"**Đoạn {i+1}** (Nguồn: `{chunk['filename']}` - Độ tương đồng: {chunk['similarity']*100:.1f}%):\n> {chunk['text']}\n\n"
            
        offline_answer += "\n*Lưu ý: Để nhận câu trả lời tổng hợp thông minh từ AI, vui lòng nhập **Gemini API Key** ở thanh bên trái.*"
        
        return {
            "answer": offline_answer,
            "prompt": prompt,
            "mode": "offline"
        }

    def query(self, question: str, top_k: int = 3) -> dict:
        """
        TOÀN BỘ QUY TRÌNH RAG (PIPELINE):
        1. Tạo vector cho câu hỏi (Query Embedding).
        2. Tìm kiếm các đoạn tài liệu tương thích nhất (Retrieval).
        3. Ghép Prompt và gửi cho LLM để sinh câu trả lời (Generation).
        """
        # 1. Chuyển câu hỏi của user thành vector
        query_vector = self.get_embedding(question)
        
        # 2. Tìm top_k đoạn văn tương tự nhất
        context_chunks = self.vector_store.search(query_vector, top_k=top_k)
        
        # Nếu chưa tải lên tài liệu nào
        if not context_chunks:
            return {
                "answer": "Không có tài liệu nào trong hệ thống. Vui lòng tải lên tài liệu (TXT, MD, PDF) trước khi đặt câu hỏi.",
                "context": [],
                "mode": "empty"
            }
            
        # 3. Gửi câu hỏi và ngữ cảnh tìm được để tạo câu trả lời
        response_data = self.generate_response(question, context_chunks)
        
        # Trả kèm theo danh sách các ngữ cảnh được dùng để frontend hiển thị chi tiết
        response_data["context"] = [
            {"filename": c["filename"], "text": c["text"], "similarity": c["similarity"]} 
            for c in context_chunks
        ]
        
        return response_data

