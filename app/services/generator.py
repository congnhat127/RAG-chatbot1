import google.generativeai as genai
from app.core import config

class GeneratorService:
    """
    DỊCH VỤ SINH CÂU TRẢ LỜI (GENERATOR SERVICE):
    Sử dụng mô hình ngôn ngữ lớn (LLM) để tạo câu trả lời dựa trên câu hỏi và ngữ cảnh truy xuất.
    """
    def __init__(self):
        self.model_name = "models/gemini-2.5-flash"
        self.model = None
        self.api_key_valid = False
        self.initialize_model()

    def initialize_model(self):
        """Khởi tạo mô hình Gemini."""
        if config.GEMINI_API_KEY:
            try:
                # Cấu hình API Key cho thư viện GenerativeAI
                genai.configure(api_key=config.GEMINI_API_KEY)
                # Cấu hình mô hình kèm chỉ thị hệ thống (system instructions) để định hình tính cách AI
                self.model = genai.GenerativeModel(
                    model_name=self.model_name,
                    system_instruction=(
                        "Bạn là một trợ lý AI thông minh chuyên trả lời câu hỏi dựa trên tài liệu được cung cấp. "
                        "Nhiệm vụ của bạn là sử dụng NGỮ CẢNH (Context) được cung cấp để trả lời CÂU HỎI (Question) của người dùng một cách chính xác, trung thực và chi tiết nhất có thể. "
                        "Nếu thông tin trong ngữ cảnh không đủ để trả lời câu hỏi, hãy lịch sự thông báo rằng 'Tài liệu hiện tại không chứa thông tin này' thay vì tự bịa đặt câu trả lời. "
                        "Tuyệt đối không sử dụng kiến thức bên ngoài tài liệu nếu câu hỏi hướng vào nội dung tài liệu. "
                        "Luôn trả lời bằng ngôn ngữ của câu hỏi (mặc định là tiếng Việt) và trích dẫn nguồn tài liệu từ tiêu đề hoặc tên file nếu cần thiết."
                    )
                )
                self.api_key_valid = True
                print(f"✅ Đã khởi tạo thành công Generator sử dụng mô hình {self.model_name}.")
            except Exception as e:
                self.api_key_valid = False
                print(f"⚠️ Không thể khởi tạo mô hình Gemini Generator. Lỗi: {e}")
        else:
            self.api_key_valid = False
            print("ℹ️ Chưa cấu hình GEMINI_API_KEY. Không thể sử dụng Generator trực tuyến.")

    def update_api_key(self, api_key: str):
        """Cập nhật nóng API Key mới khi ứng dụng đang chạy."""
        config.GEMINI_API_KEY = api_key
        self.initialize_model()

    def generate_response(self, query: str, context: str) -> str:
        """
        Sinh câu trả lời từ câu hỏi và ngữ cảnh.
        Nếu không có API Key hoặc bị lỗi mạng, trả về thông báo lỗi chi tiết.
        """
        if not self.api_key_valid or self.model is None:
            return (
                "❌ Lỗi: Hệ thống chưa cấu hình GEMINI_API_KEY hoặc khóa API không hợp lệ. "
                "Vui lòng cấu hình khóa API hợp lệ để sử dụng dịch vụ sinh câu trả lời."
            )
            
        if not context.strip():
            return (
                "⚠️ Cảnh báo: Không tìm thấy ngữ cảnh phù hợp trong cơ sở dữ liệu. "
                "AI không thể trả lời câu hỏi này do thiếu thông tin tài liệu liên quan."
            )
            
        # Tạo prompt có cấu trúc rõ ràng
        prompt = (
            f"Dưới đây là NGỮ CẢNH chứa các đoạn tài liệu liên quan đến câu hỏi:\n"
            f"==================================================\n"
            f"{context}\n"
            f"==================================================\n\n"
            f"Dựa vào ngữ cảnh trên, hãy trả lời câu hỏi sau:\n"
            f"CÂU HỎI: {query}\n\n"
            f"CÂU TRẢ LỜI:"
        )
        
        try:
            # Gọi API sinh văn bản
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"❌ Lỗi kết nối khi gọi API sinh câu trả lời của Google Gemini: {e}"

# Khởi tạo một thực thể dùng chung
generator_service = GeneratorService()
