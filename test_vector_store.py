import sys
from pathlib import Path

# Thêm thư mục hiện tại vào Python path để có thể import từ app
sys.path.append(str(Path(__file__).resolve().parent))

from app.services.document_parser import parse_file, chunk_text
from app.storage.vector_store import vector_store
from app.core import config

def main():
    print("=== KIỂM THỬ TOÀN DIỆN: PARSE -> CHUNK -> EMBED -> STORE -> SEARCH ===")
    
    # 1. Định nghĩa tệp tin đầu vào
    file_path = Path("data/Trần Hậu Thái Duy.docx")
    
    if not file_path.exists():
        print(f"❌ Không tìm thấy tệp tin: {file_path}")
        print("Vui lòng đặt tệp tin này vào thư mục 'data/' của dự án.")
        return

    # 2. Xóa sạch dữ liệu cũ trong DB để test sạch sẽ
    print("Dọn dẹp database cũ...")
    vector_store.clear()
    print("-" * 60)

    try:
        # 3. Đọc nội dung tệp tin
        print(f"1. Đang trích xuất nội dung file '{file_path.name}'...")
        raw_text = parse_file(file_path)
        print(f"-> Đọc được: {len(raw_text)} ký tự.")
        
        # 4. Chia nhỏ văn bản thành các chunks
        print("\n2. Đang thực hiện chia nhỏ văn bản (Recursive Chunking)...")
        chunks = chunk_text(
            raw_text, 
            chunk_size=config.DEFAULT_CHUNK_SIZE, 
            chunk_overlap=config.DEFAULT_CHUNK_OVERLAP,
            doc_name=file_path.name
        )
        print(f"-> Tạo được: {len(chunks)} chunks.")
        
        # 5. Đưa dữ liệu vào Vector Store (tự động nhúng hàng loạt)
        print("\n3. Đang nhúng vector và nạp vào database cục bộ...")
        vector_store.add_documents(chunks, doc_name=file_path.name)
        
        # 6. Thực hiện truy vấn thử nghiệm
        print("-" * 60)
        # Thay đổi câu hỏi này để khớp với nội dung tài liệu thực tế của bạn
        query = "Trần Hậu Thái Duy" 
        print(f"🔍 Câu hỏi tìm kiếm: '{query}'")
        
        print("\nĐang thực hiện tìm kiếm ngữ nghĩa...")
        search_results = vector_store.similarity_search(query, top_k=3)
        
        # 7. Hiển thị kết quả tìm kiếm
        print(f"\n=== KẾT QUẢ TÌM KIẾM (TOP 3) ===")
        for idx, res in enumerate(search_results):
            print(f"\n[HẠNG #{idx + 1}] (Điểm số Cosine Similarity: {res['score']:.4f})")
            print(f"Nguồn: {res['metadata']['doc_name']}")
            print(f"Nội dung đoạn văn:")
            print(res['content'])
            print("-" * 50)
            
    except Exception as e:
        print(f"❌ Lỗi trong quá trình kiểm thử: {e}")

if __name__ == "__main__":
    main()
