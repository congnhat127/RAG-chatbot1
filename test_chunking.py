import sys
from pathlib import Path

# Thêm thư mục hiện tại vào Python path để có thể import từ app
sys.path.append(str(Path(__file__).resolve().parent))

from app.services.document_parser import parse_file, chunk_text
from app.core import config

def main():
    # Nhập đường dẫn tệp bạn muốn kiểm thử tại đây
    # Sử dụng tài liệu paper2.pdf
    file_path = Path("data/Trần Hậu Thái Duy.docx")

    
    if not file_path.exists():
        print(f"❌ Không tìm thấy file: {file_path}")
        return
        
    print(f"=== KIỂM THỬ CHUNKING TỆP: {file_path.name} ===")
    
    try:
        # 1. Trích xuất text từ tệp
        raw_text = parse_file(file_path)
        print(f"Tổng số ký tự đọc được: {len(raw_text)}")
        
        # 2. Cắt nhỏ văn bản thành các chunks
        # Kích thước chunk: config.DEFAULT_CHUNK_SIZE (500)
        # Độ chồng lấn: config.DEFAULT_CHUNK_OVERLAP (50)
        chunks = chunk_text(
            raw_text, 
            chunk_size=config.DEFAULT_CHUNK_SIZE, 
            chunk_overlap=config.DEFAULT_CHUNK_OVERLAP,
            doc_name=file_path.name
        )

        print(f"Tổng số Chunks được tạo: {len(chunks)}")
        print("=" * 60)
        
        # 3. In các chunks ra màn hình để kiểm tra
        for idx, chunk in enumerate(chunks):
            print(f"\n[CHUNK #{idx + 1}] (Dài {len(chunk)} ký tự):")
            print(chunk)
            print("-" * 50)
            
    except Exception as e:
        print(f"❌ Có lỗi trong quá trình chạy thử: {e}")

if __name__ == "__main__":
    main()
