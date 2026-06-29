import re
import math
import os
import google.generativeai as genai
from pathlib import Path
from app.core import config
from app.core.document_parser import parse_file, chunk_text

class SimpleVectorStore:
    def __init__(self):
        # Format: { doc_id: { "filename": str, "chunks": [ { "text": str, "vector": list[float] } ] } }
        self.documents = {}

    def add_document(self, doc_id: str, filename: str, chunks_data: list):
        self.documents[doc_id] = {
            "filename": filename,
            "chunks": chunks_data # list of {"text": text, "vector": vector}
        }

    def delete_document(self, doc_id: str):
        if doc_id in self.documents:
            del self.documents[doc_id]

    def get_all_documents(self):
        result = []
        for doc_id, doc in self.documents.items():
            result.append({
                "id": doc_id,
                "filename": doc["filename"],
                "chunk_count": len(doc["chunks"])
            })
        return result

    def search(self, query_vector: list[float], top_k: int = 3) -> list[dict]:
        """
        Searches all chunks across all documents using Cosine Similarity.
        Returns top_k most similar chunks.
        """
        all_results = []
        
        # Calculate cosine similarity for each chunk
        for doc_id, doc in self.documents.items():
            for chunk in doc["chunks"]:
                vec1 = query_vector
                vec2 = chunk["vector"]
                
                # Cosine similarity formula: (A . B) / (||A|| * ||B||)
                dot_product = sum(a * b for a, b in zip(vec1, vec2))
                mag1 = math.sqrt(sum(a * a for a in vec1))
                mag2 = math.sqrt(sum(b * b for b in vec2))
                
                if mag1 == 0 or mag2 == 0:
                    similarity = 0.0
                else:
                    similarity = dot_product / (mag1 * mag2)
                
                all_results.append({
                    "doc_id": doc_id,
                    "filename": doc["filename"],
                    "text": chunk["text"],
                    "similarity": similarity
                })
        
        # Sort by similarity descending
        all_results.sort(key=lambda x: x["similarity"], reverse=True)
        return all_results[:top_k]


class RAGEngine:
    def __init__(self):
        self.vector_store = SimpleVectorStore()
        self.api_key_valid = False
        self._initialize_gemini()

    def _initialize_gemini(self):
        """Initializes the Google Gemini API if a key is provided."""
        if config.GEMINI_API_KEY:
            try:
                genai.configure(api_key=config.GEMINI_API_KEY)
                self.api_key_valid = True
                print("Gemini API configured successfully.")
            except Exception as e:
                print(f"Error configuring Gemini API: {e}")
                self.api_key_valid = False
        else:
            print("No Gemini API key found. RAG chatbot will run in offline demo mode.")
            self.api_key_valid = False

    def update_api_key(self, api_key: str):
        """Updates the API Key dynamically at runtime (if configured via UI)."""
        config.GEMINI_API_KEY = api_key
        self._initialize_gemini()

    def get_embedding(self, text: str) -> list[float]:
        """
        Generates embedding vector. Uses Gemini embedding if API key is present.
        Falls back to a 128-dim hashing TF-IDF vectorizer if offline.
        """
        if self.api_key_valid:
            try:
                # Use Gemini text embedding model
                response = genai.embed_content(
                    model="models/text-embedding-004",
                    contents=text,
                    task_type="retrieval_document"
                )
                return response["embedding"]
            except Exception as e:
                print(f"Gemini embedding failed: {e}. Falling back to offline embedding.")
        
        # Fallback Offline Vectorizer: 128-dimensional word hash bag
        dim = 128
        vector = [0.0] * dim
        words = re.findall(r'\w+', text.lower())
        if not words:
            return [0.0] * dim
            
        for word in words:
            # Hash word to one of the 128 buckets
            h = hash(word) % dim
            vector[h] += 1.0
            
        # Normalize to unit vector
        magnitude = math.sqrt(sum(x * x for x in vector))
        if magnitude > 0:
            vector = [x / magnitude for x in vector]
            
        return vector

    def add_document(self, file_path: Path) -> dict:
        """
        Parses, chunks, embeds, and adds a document to the vector store.
        """
        doc_id = file_path.stem.lower().replace(" ", "_")
        filename = file_path.name
        
        # Parse
        content = parse_file(file_path)
        
        # Chunk
        chunks = chunk_text(content, config.DEFAULT_CHUNK_SIZE, config.DEFAULT_CHUNK_OVERLAP)
        
        if not chunks:
            raise ValueError("Document has no text content to process.")
            
        # Embed
        chunks_data = []
        for chunk in chunks:
            vector = self.get_embedding(chunk)
            chunks_data.append({
                "text": chunk,
                "vector": vector
            })
            
        # Store
        self.vector_store.add_document(doc_id, filename, chunks_data)
        
        return {
            "id": doc_id,
            "filename": filename,
            "chunk_count": len(chunks)
        }

    def delete_document(self, doc_id: str):
        self.vector_store.delete_document(doc_id)

    def get_documents(self) -> list:
        return self.vector_store.get_all_documents()

    def generate_response(self, question: str, context_chunks: list[dict]) -> dict:
        """
        Sends context and query to Gemini model, returning the generated response.
        If offline, generates an educational mock response displaying the retrieved context.
        """
        context_text = "\n\n".join([
            f"[Source: {chunk['filename']}, Similarity: {chunk['similarity']:.2f}]\n{chunk['text']}"
            for chunk in context_chunks
        ])
        
        prompt = f"""Bạn là một trợ lý RAG Chatbot hữu ích. Hãy trả lời câu hỏi của người dùng chỉ dựa trên phần Ngữ cảnh (Context) được cung cấp dưới đây. 
Nếu thông tin không có trong Ngữ cảnh, hãy nói rõ là "Tôi không tìm thấy thông tin này trong tài liệu của bạn" và cố gắng gợi ý những gì có trong ngữ cảnh. Không tự bịa câu trả lời ngoài ngữ cảnh.

Ngữ cảnh:
{context_text}

Câu hỏi: {question}
Trả lời (Bằng tiếng Việt):"""

        if self.api_key_valid:
            try:
                # Use gemini-1.5-flash
                model = genai.GenerativeModel("gemini-1.5-flash")
                response = model.generate_content(prompt)
                return {
                    "answer": response.text,
                    "prompt": prompt,
                    "mode": "ai"
                }
            except Exception as e:
                print(f"Gemini generation failed: {e}")
                
        # Offline mode response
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
        Full RAG pipeline: Query Embedding -> Search -> Prompt -> Generate
        """
        # 1. Embed query
        query_vector = self.get_embedding(question)
        
        # 2. Retrieve relevant chunks
        context_chunks = self.vector_store.search(query_vector, top_k=top_k)
        
        if not context_chunks:
            return {
                "answer": "Không có tài liệu nào trong hệ thống. Vui lòng tải lên tài liệu (TXT, MD, PDF) trước khi đặt câu hỏi.",
                "context": [],
                "mode": "empty"
            }
            
        # 3. Generate response
        response_data = self.generate_response(question, context_chunks)
        response_data["context"] = [
            {"filename": c["filename"], "text": c["text"], "similarity": c["similarity"]} 
            for c in context_chunks
        ]
        
        return response_data
