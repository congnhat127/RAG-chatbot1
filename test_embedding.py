import sys
from pathlib import Path

# Thêm thư mục hiện tại vào Python path để có thể import từ app
sys.path.append(str(Path(__file__).resolve().parent))

from app.services.embedding import embedding_service
from app.core import config

def main():
    print("=== KIỂM THỬ DỊCH VỤ VECTOR HÓA (EMBEDDING SERVICE) ===")
    
    # 1. Kiểm tra cấu hình và chế độ chạy hiện tại
    print(f"Trạng thái API Key hiện tại: {'Đã cấu hình' if config.GEMINI_API_KEY else 'Trống'}")
    print(f"Chế độ hoạt động của dịch vụ: {'ONLINE (Gemini API)' if embedding_service.api_key_valid else 'OFFLINE (Fallback Hashing)'}")
    print("-" * 60)
    
    # 2. Tạo vector nhúng cho câu văn mẫu
    sample_text = "Hệ thống RAG giúp chatbot trả lời câu hỏi dựa trên tài liệu thực tế."
    print(f"Văn bản thử nghiệm: '{sample_text}'")
    
    try:
        vector = embedding_service.get_embedding(sample_text)
        
        # 3. Xác thực cấu trúc Vector nhận về
        print("✅ Tạo Vector thành công!")
        print(f"- Kiểu dữ liệu nhận về: {type(vector)}")
        print(f"- Số chiều của Vector: {len(vector)} chiều (Kỳ vọng: 768)")
        print(f"- 5 phần tử đầu tiên của Vector: {vector[:5]}")
        print("-" * 60)
        
        # 4. Kiểm tra tính nhất quán (Deterministic Check)
        print("Kiểm tra tính nhất quán: Nhúng cùng một câu lần 2...")
        vector_2 = embedding_service.get_embedding(sample_text)
        is_identical = (vector == vector_2)
        print(f"-> Hai vector nhúng của cùng một câu có trùng khớp hoàn toàn? {is_identical}")
        
        # 5. Kiểm tra nhúng hàng loạt (Batch Embedding Check)
        print("-" * 60)
        print("Kiểm tra nhúng hàng loạt (Batch Embedding)...")
        batch_texts = [
            "Quy định thời gian làm việc bắt đầu từ 08:30 sáng.",
            "Công ty hỗ trợ cung cấp máy tính xách tay cấu hình cao.",
            "Không chia sẻ mã nguồn dự án ra bên ngoài."
        ]
        batch_vectors = embedding_service.get_embeddings_batch(batch_texts)
        print(f"✅ Nhúng hàng loạt thành công!")
        print(f"- Số lượng vector nhận về: {len(batch_vectors)} (Kỳ vọng: 3)")
        print(f"- Số chiều của vector thứ nhất: {len(batch_vectors[0])} chiều (Kỳ vọng: 768)")
        
    except Exception as e:
        print(f"❌ Có lỗi xảy ra khi kiểm thử vector: {e}")


if __name__ == "__main__":
    main()
