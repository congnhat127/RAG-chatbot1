import re
from pathlib import Path
from pypdf import PdfReader

def parse_file(file_path: Path) -> str:
    """
    HÀM ĐỌC NỘI DUNG FILE:
    Nhận đường dẫn file (Path), kiểm tra đuôi file và trích xuất toàn bộ text thô.
    Hỗ trợ các định dạng: .txt, .md, và .pdf.
    """
    # Lấy phần mở rộng của file và chuyển về chữ thường (ví dụ: .pdf)
    suffix = file_path.suffix.lower()
    
    # 1. Nếu là file văn bản thuần (.txt hoặc .md)
    if suffix in [".txt", ".md"]:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read() # Đọc toàn bộ nội dung file và trả về chuỗi
            
    # 2. Nếu là file tài liệu định dạng PDF
    elif suffix == ".pdf":
        text = []
        # Khởi tạo đối tượng đọc PDF của thư viện pypdf
        reader = PdfReader(file_path)
        # Duyệt qua từng trang của file PDF
        for page in reader.pages:
            page_text = page.extract_text() # Trích xuất văn bản từ trang hiện tại
            if page_text:
                text.append(page_text)
        # Ghép văn bản của tất cả các trang lại, ngăn cách bằng 2 dấu xuống dòng
        return "\n\n".join(text)
        
    # 3. Định dạng không được hỗ trợ
    else:
        raise ValueError(f"Định dạng file không hỗ trợ: {suffix}")

def chunk_text(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> list[str]:
    """
    HÀM CHIA NHỎ VĂN BẢN (CHUNKING):
    Cắt chuỗi text dài thành các đoạn nhỏ (chunks) tối đa `chunk_size` ký tự.
    Có độ trùng lặp `chunk_overlap` ký tự giữa 2 đoạn liền kề để tránh mất ngữ cảnh.
    Cố gắng giữ nguyên vẹn câu văn (không cắt đôi câu giữa chừng).
    """
    # Nếu văn bản rỗng, trả về danh sách rỗng
    if not text or not text.strip():
        return []
        
    # TÁCH ĐOẠN DỰA TRÊN DẤU CÂU:
    # Sử dụng Regex tách theo: xuống dòng kép (\n\n), xuống dòng đơn (\n), chấm câu (. ), chấm hỏi (? ), chấm than (! )
    # Dấu ngoặc tròn () trong Regex giúp giữ lại các dấu tách này trong danh sách kết quả
    raw_segments = re.split(r'(\n\n|\n|\. |\? |\! )', text)
    
    # GHÉP LẠI DELIMITER VÀO CUỐI PHẦN VĂN BẢN TƯƠNG ỨNG:
    # Ví dụ: ["Hôm nay đẹp trời", ". ", "Tôi đi chơi"] -> ["Hôm nay đẹp trời. ", "Tôi đi chơi"]
    segments = []
    current_segment = ""
    
    for item in raw_segments:
        if not item:
            continue
        # Nếu phần tử hiện tại là dấu kết thúc (delimiter)
        if item in ["\n\n", "\n", ". ", "? ", "! "]:
            current_segment += item # Cộng dồn dấu kết thúc vào đoạn đang ghép
            segments.append(current_segment)
            current_segment = "" # Reset đoạn đang ghép
        else:
            if current_segment:
                segments.append(current_segment)
            current_segment = item
            
    if current_segment:
        segments.append(current_segment)
        
    # TIẾN HÀNH GOM CÁC CÂU LẠI THÀNH CHUNKS THEO KÍCH THƯỚC YÊU CẦU:
    chunks = []
    current_chunk = ""
    
    for seg in segments:
        seg_strip = seg.strip()
        if not seg_strip:
            continue
            
        # Nếu cộng thêm câu mới này vào mà vượt quá kích thước tối đa (chunk_size)
        if len(current_chunk) + len(seg) > chunk_size:
            if current_chunk:
                chunks.append(current_chunk.strip()) # Lưu chunk hiện tại vào danh sách
            
            # TẠO CHUNK MỚI KÈM ĐỘ TRÙNG LẶP (OVERLAP):
            # Lấy phần đuôi (overlap) của chunk cũ ghép vào đầu chunk mới để giữ ngữ cảnh liền mạch
            if len(current_chunk) > chunk_overlap:
                overlap_text = current_chunk[-chunk_overlap:]
                current_chunk = overlap_text + " " + seg
            else:
                current_chunk = seg
        else:
            # Nếu chưa vượt quá kích thước, tiếp tục nối thêm câu vào chunk hiện tại
            if current_chunk:
                current_chunk += " " + seg
            else:
                current_chunk = seg
                
    # Lưu lại chunk cuối cùng nếu còn sót
    if current_chunk:
        chunks.append(current_chunk.strip())
        
    return chunks

