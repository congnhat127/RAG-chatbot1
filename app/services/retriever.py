from app.storage.vector_store import vector_store

class RetrieverService:
    """
    DỊCH VỤ TRUY XUẤT (RETRIEVER SERVICE):
    Kết nối giữa Vector Store và Generator.
    - Tìm kiếm các đoạn văn bản tương quan với câu hỏi từ database.
    - Định dạng chúng thành một chuỗi ngữ cảnh (Context String) rõ ràng để nhồi vào prompt cho LLM.
    """
    def retrieve_context(self, query: str, top_k: int = 3) -> tuple[str, list[dict]]:
        """
        Truy xuất các đoạn văn bản liên quan và gộp chúng thành một chuỗi ngữ cảnh hoàn chỉnh.
        Trả về:
        - context_str: Chuỗi văn bản ngữ cảnh được định dạng sạch sẽ.
        - raw_results: Danh sách thô các kết quả tìm kiếm gồm score và metadata.
        """
        results = vector_store.similarity_search(query, top_k=top_k)
        if not results:
            return "", []
            
        context_parts = []
        for idx, res in enumerate(results):
            doc_name = res["metadata"].get("doc_name", "Không rõ nguồn")
            # Định dạng rõ ràng từng phần để LLM dễ nhận diện ranh giới giữa các tài liệu
            context_parts.append(
                f"[Đoạn tài liệu #{idx + 1}] (Nguồn: {doc_name}):\n"
                f"{res['content']}"
            )
            
        context_str = "\n\n---\n\n".join(context_parts)
        return context_str, results

# Khởi tạo một thực thể dùng chung
retriever_service = RetrieverService()
