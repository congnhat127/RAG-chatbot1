import sys
from pathlib import Path

# Thêm thư mục hiện tại vào Python path để có thể import từ app
sys.path.append(str(Path(__file__).resolve().parent))

from app.services.retriever import retriever_service
from app.services.generator import generator_service
from app.storage.vector_store import vector_store

def test_rag(query: str):
    print(f"\n============================================================")
    print(f"❓ CÂU HỎI: '{query}'")
    print(f"============================================================")
    
    # 1. TRUY XUẤT (RETRIEVER)
    print("Step 1: Đang truy xuất ngữ cảnh liên quan...")
    context, raw_results = retriever_service.retrieve_context(query, top_k=3)
    
    if not context:
        print("⚠️ Không tìm thấy ngữ cảnh nào trong DB.")
        return
        
    print(f"-> Đã lấy được {len(raw_results)} đoạn tài liệu liên quan.")
    for idx, res in enumerate(raw_results):
        print(f"   [{idx+1}] Source: {res['metadata']['doc_name']} | Score: {res['score']:.4f}")
        
    # 2. SINH CÂU TRẢ LỜI (GENERATOR)
    print("\nStep 2: Đang gửi lên Gemini LLM để tổng hợp câu trả lời...")
    answer = generator_service.generate_response(query, context)
    
    print("\n🤖 AI TRẢ LỜI:")
    print(answer)
    print("============================================================\n")

def main():
    print("=== KIỂM THỬ HỆ THỐNG RAG CHATBOT ===")
    
    # Kiểm tra xem Database có dữ liệu chưa
    if not vector_store.data:
        print("❌ Cơ sở dữ liệu Vector trống!")
        print("Vui lòng chạy file 'test_vector_store.py' trước để nạp dữ liệu từ file Word.")
        return
        
    print(f"Database đang có: {len(vector_store.data)} vector đoạn văn.")
    print("-" * 60)
    
    # 3 câu hỏi kiểm nghiệm khác nhau để test tính chính xác của RAG
    # Câu 1: Câu hỏi có trong tài liệu (về lời cảm ơn)
    test_rag("Trần Hậu Thái Duy bày tỏ lòng biết ơn tới ai trong báo cáo?")
    
    # Câu 2: Câu hỏi về kỹ năng tích lũy (có trong tài liệu)
    test_rag("Quá trình thực hiện báo cáo giúp tác giả củng cố và nâng cao những kỹ năng gì?")
    
    # Câu 3: Câu hỏi ngoài tài liệu (AI không được bịa đặt mà phải từ chối lịch sự)
    test_rag("Ai là tổng thống đầu tiên của nước Mỹ?")

if __name__ == "__main__":
    main()
