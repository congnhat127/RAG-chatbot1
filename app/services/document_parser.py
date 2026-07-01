import re
from pathlib import Path
from pypdf import PdfReader

# =====================================================================
# 1. HÀM TRÍCH XUẤT VĂN BẢN TỪ FILE (PDF, TXT, MD)
# =====================================================================
def parse_file(file_path: Path) -> str:
    """
    Đọc tệp tin tài liệu và trả về toàn bộ nội dung dưới dạng chuỗi văn bản (String).
    Hỗ trợ định dạng: .txt, .md, .pdf
    """
    # Lấy đuôi mở rộng của file (chuyển về chữ thường để so sánh)
    suffix = file_path.suffix.lower()
    
    if suffix in [".txt", ".md"]:
        # Mở file văn bản thuần túy với mã hóa UTF-8 để tránh lỗi hiển thị tiếng Việt
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
            
    elif suffix == ".pdf":
        text = ""
        # Sử dụng thư viện pypdf để đọc file PDF
        reader = PdfReader(file_path)
        # Duyệt qua từng trang của tài liệu PDF để trích xuất chữ
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text
        
    else:
        raise ValueError(f"Định dạng file {suffix} không được hỗ trợ.")

# =====================================================================
# 2. THUẬT TOÁN CHIA NHỎ VĂN BẢN THEO CÂU (SENTENCE-AWARE CHUNKING)
# =====================================================================
def chunk_text(text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> list[str]:
    """
    Chia nhỏ một văn bản lớn thành các đoạn văn ngắn (chunks) có độ dài tối đa là chunk_size.
    Đặc điểm nổi bật:
    - Không cắt đôi câu ở giữa chừng (chia theo dấu câu kết thúc như . ? !).
    - Có khoảng gối đầu (overlap) giữa các đoạn liền kề để duy trì tính liên kết ngữ cảnh.
    """
    # Bước A: Làm sạch văn bản (loại bỏ các khoảng trắng thừa, xuống dòng liên tiếp)
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Bước B: Tách văn bản thành danh sách các câu hoàn chỉnh
    # Regex (?<=[.!?])\s+ tìm các khoảng trắng đứng ngay sau dấu chấm, hỏi, hoặc chấm than
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    chunks = []
    current_chunk = []
    current_length = 0
    
    for sentence in sentences:
        sentence_len = len(sentence)
        
        # Trường hợp ngoại lệ: Nếu bản thân 1 câu quá dài vượt quá chunk_size,
        # chúng ta buộc phải đưa nó vào một chunk riêng biệt để tránh mất dữ liệu.
        if sentence_len > chunk_size:
            # Nếu trước đó đang có một chunk dở dang, lưu nó lại trước
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                current_length = 0
            chunks.append(sentence)
            continue
            
        # Bước C: Kiểm tra xem nếu thêm câu này vào thì có vượt quá giới hạn chunk_size không
        # (cộng thêm 1 ký tự khoảng trắng nối giữa các câu nếu current_chunk không rỗng)
        if current_length + sentence_len + (1 if current_chunk else 0) > chunk_size:
            # 1. Lưu chunk hiện tại lại thành một đoạn văn hoàn chỉnh
            chunks.append(" ".join(current_chunk))
            
            # 2. Tạo phần gối đầu (overlap) bằng cách giữ lại một vài câu ở cuối chunk trước.
            # Chúng ta sẽ duyệt ngược từ cuối current_chunk để chọn các câu làm gối đầu.
            overlap_chunk = []
            overlap_len = 0
            for s in reversed(current_chunk):
                if overlap_len + len(s) + (1 if overlap_chunk else 0) <= chunk_overlap:
                    # Chèn câu vào đầu danh sách overlap để giữ đúng thứ tự đọc
                    overlap_chunk.insert(0, s)
                    overlap_len += len(s) + 1
                else:
                    break
            
            # Gán phần gối đầu làm điểm xuất phát cho chunk mới
            current_chunk = overlap_chunk
            current_length = overlap_len
            
        # Thêm câu hiện tại vào chunk đang dựng
        current_chunk.append(sentence)
        current_length += sentence_len + (1 if len(current_chunk) > 1 else 0)
        
    # Bước D: Nạp nốt đoạn cuối cùng còn lại vào danh sách kết quả
    if current_chunk:
        chunks.append(" ".join(current_chunk))
        
    # Loại bỏ các chunk rỗng nếu có
    return [c.strip() for c in chunks if c.strip()]
