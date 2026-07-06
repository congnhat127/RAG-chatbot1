import re
from pathlib import Path
from pypdf import PdfReader
import docx

# =====================================================================
# 1. HÀM TRÍCH XUẤT VĂN BẢN VÀ BẢNG BIỂU TỪ FILE
# =====================================================================
def parse_file(file_path: Path) -> str:
    """
    Đọc tệp tin tài liệu và trả về toàn bộ nội dung dưới dạng chuỗi văn bản (String).
    Hỗ trợ định dạng: .txt, .md, .pdf, .docx
    Đặc biệt đối với .docx: Hỗ trợ trích xuất bảng biểu ở dạng Markdown Table theo đúng thứ tự.
    """
    suffix = file_path.suffix.lower()
    
    if suffix in [".txt", ".md"]:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
            
    elif suffix == ".pdf":
        text = []
        reader = PdfReader(file_path)
        for idx, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                # Giữ nguyên cấu trúc các dòng để thuật toán phân cấp hoạt động tốt
                text.append(page_text)
        return "\n\n".join(text)
        
    elif suffix == ".docx":
        # Import các đối tượng cấu trúc XML của python-docx để duyệt theo thứ tự xuất hiện
        from docx.oxml.table import CT_Tbl
        from docx.oxml.text.paragraph import CT_P
        from docx.table import Table as DocxTable
        from docx.text.paragraph import Paragraph as DocxParagraph
        
        doc = docx.Document(file_path)
        elements = []
        
        # Duyệt qua toàn bộ phần tử trong body của file Word (đảm bảo đúng thứ tự đọc)
        for child in doc.element.body:
            # Nếu phần tử là Đoạn văn (Paragraph)
            if isinstance(child, CT_P):
                p = DocxParagraph(child, doc)
                if p.text.strip():
                    elements.append(p.text)
                    
            # Nếu phần tử là Bảng (Table)
            elif isinstance(child, CT_Tbl):
                table = DocxTable(child, doc)
                md_table = []
                # Chuyển đổi bảng thành định dạng Markdown Table
                for row_idx, row in enumerate(table.rows):
                    # Lấy text từng ô và làm sạch khoảng trắng trong ô
                    cells = [re.sub(r'\s+', ' ', cell.text).strip() for cell in row.cells]
                    md_table.append("| " + " | ".join(cells) + " |")
                    
                    # Thêm dòng kẻ ngăn cách tiêu đề (header) ở hàng đầu tiên
                    if row_idx == 0:
                        separator = "|" + "|".join(["---"] * len(cells)) + "|"
                        md_table.append(separator)
                
                if md_table:
                    elements.append("\n" + "\n".join(md_table) + "\n")
                    
        return "\n\n".join(elements)
        
    else:
        raise ValueError(f"Định dạng file {suffix} không được hỗ trợ.")

# =====================================================================
# 2. THUẬT TOÁN CẮT PHÂN CẤP NÂNG CAO (RECURSIVE CHARACTER SPLITTER)
# =====================================================================
def chunk_text(text: str, chunk_size: int = 500, chunk_overlap: int = 50, doc_name: str = "") -> list[str]:
    """
    Chia nhỏ văn bản bằng thuật toán phân cấp (Recursive Character Splitter):
    - Mức 1: Cắt theo đoạn văn (\n\n) để giữ cấu trúc đoạn.
    - Mức 2: Nếu đoạn văn vẫn to, cắt theo dòng (\n).
    - Mức 3: Nếu dòng vẫn to, cắt theo câu (Tránh viết tắt và số thập phân).
    - Mức 4: Nếu câu vẫn to, cắt theo từ (khoảng trắng).
    
    Đồng thời:
    - Chèn thêm tiền tố [Tài liệu: doc_name] vào đầu mỗi chunk để làm giàu ngữ cảnh (Context Enrichment).
    - Duy trì khoảng gối đầu (overlap) để không mất thông tin liên kết.
    """
    # 1. Thiết lập tiền tố ngữ cảnh
    prefix = f"[Tài liệu: {doc_name}] " if doc_name else ""
    # Giới hạn kích thước chunk thực tế sau khi trừ đi độ dài tiền tố
    adjusted_chunk_size = chunk_size - len(prefix)
    
    if adjusted_chunk_size <= 50:
        # Nếu tên file quá dài chiếm hết chỗ, hủy bỏ tiền tố để tránh lỗi chia nhỏ
        prefix = ""
        adjusted_chunk_size = chunk_size

    # 2. Biểu thức Regex tách câu thông minh (Không cắt ở số thập phân và từ viết tắt)
    # Loại trừ viết tắt tiếng Việt/Anh thông dụng bằng cách chia thành các nhóm có độ dài bằng nhau
    # (Vì Python re module yêu cầu Look-behind phải có độ rộng cố định - fixed-width)
    sentence_split_regex = (
        r'(?<!\b[A-Za-z]\.)(?<!\b[0-9]\.)'  # Chữ cái đơn (P., Q.) hoặc chữ số đơn (1., 2.)
        r'(?<!\b(?:TP|tp|Co|vs|No|no|TS|Th|Dr)\.)'  # Viết tắt dài 2 ký tự
        r'(?<!\b(?:HCM|hcm|ThS|Vol|vol|Inc)\.)'      # Viết tắt dài 3 ký tự
        r'(?<!\b(?:Corp|Prof)\.)'                    # Viết tắt dài 4 ký tự
        r'(?<!\b(?:approx)\.)'                       # Viết tắt dài 6 ký tự
        r'(?<=[.!?])\s+'                             # Dấu câu kết thúc kèm khoảng trắng
    )


    # Hàm đệ quy để cắt nhỏ văn bản dựa trên các ký tự phân tách
    def recursive_split(content: str, separators: list) -> list[str]:
        content_clean = content.strip()
        if not content_clean:
            return []
            
        # Nếu khối văn bản hiện tại đã nhỏ hơn giới hạn, không cần cắt tiếp
        if len(content_clean) <= adjusted_chunk_size:
            return [content_clean]
            
        # Nếu đã hết các ký tự phân tách để thử, buộc phải cắt cứng theo ký tự
        if not separators:
            return [content_clean[i:i + adjusted_chunk_size] for i in range(0, len(content_clean), adjusted_chunk_size)]
            
        current_sep = separators[0]
        next_seps = separators[1:]
        
        # Tách chuỗi theo bộ chia hiện tại
        raw_parts = []
        if current_sep == "SENTENCE":
            raw_parts = re.split(sentence_split_regex, content_clean)
        else:
            raw_parts = content_clean.split(current_sep)
            
        # Duyệt và đệ quy xuống các phần tử con
        final_parts = []
        for part in raw_parts:
            part_strip = part.strip()
            if not part_strip:
                continue
            if len(part_strip) <= adjusted_chunk_size:
                final_parts.append(part_strip)
            else:
                # Gọi đệ quy với cấp độ chia nhỏ tiếp theo
                final_parts.extend(recursive_split(part_strip, next_seps))
        return final_parts

    # Thực hiện bẻ gãy văn bản thành các "mẩu xương" cơ bản (base splits)
    # Thứ tự ưu tiên cắt: Đoạn -> Dòng -> Câu -> Khoảng trắng
    base_splits = recursive_split(text, ["\n\n", "\n", "SENTENCE", " "])

    # 3. Gom các mẩu xương này lại thành các chunk có kích thước mong muốn kèm overlap
    chunks = []
    current_chunk_splits = []
    current_len = 0

    for split in base_splits:
        split_len = len(split)
        
        # Kiểm tra nếu cộng thêm mẩu này có vượt quá size không
        # (cộng thêm 1 ký tự dấu cách nối giữa các mẩu)
        if current_len + split_len + (1 if current_chunk_splits else 0) > adjusted_chunk_size:
            if current_chunk_splits:
                # Đóng chunk hiện tại và thêm tiền tố ngữ cảnh
                chunk_text_content = prefix + "\n".join(current_chunk_splits)
                chunks.append(chunk_text_content)
                
                # Tính toán phần gối đầu (overlap) cho chunk tiếp theo
                overlap_splits = []
                overlap_len = 0
                for s in reversed(current_chunk_splits):
                    if overlap_len + len(s) + (1 if overlap_splits else 0) <= chunk_overlap:
                        overlap_splits.insert(0, s)
                        overlap_len += len(s) + 1
                    else:
                        break
                current_chunk_splits = overlap_splits
                current_len = overlap_len
            else:
                # Trường hợp đặc biệt: bản thân mẩu này đã lớn hơn adjusted_chunk_size
                chunks.append(prefix + split)
                continue
                
        current_chunk_splits.append(split)
        current_len += split_len + (1 if len(current_chunk_splits) > 1 else 0)

    # Đóng nốt chunk cuối cùng
    if current_chunk_splits:
        chunks.append(prefix + "\n".join(current_chunk_splits))

    return [c.strip() for c in chunks if c.strip()]
