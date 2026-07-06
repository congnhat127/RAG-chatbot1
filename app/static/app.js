// ==========================================================================
// 1. CÁC THỰC THỂ GIAO DIỆN (DOM ELEMENTS)
// ==========================================================================
const apiKeyInput = document.getElementById("api-key-input");
const saveKeyBtn = document.getElementById("save-key-btn");
const fileInput = document.getElementById("file-input");
const dropZone = document.getElementById("drop-zone");
const uploadProgress = document.getElementById("upload-progress");
const progressFill = document.querySelector(".progress-fill");
const documentList = document.getElementById("document-list");
const docCount = document.getElementById("doc-count");
const clearDbBtn = document.getElementById("clear-db-btn");
const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const queryInput = document.getElementById("query-input");
const topKSelect = document.getElementById("top-k-select");
const backendStatus = document.getElementById("backend-status");
const statusDot = document.getElementById("status-dot");
const statusLabel = document.getElementById("status-label");

// ==========================================================================
// 2. KHỞI TẠO & KIỂM TRA TRẠNG THÁI HỆ THỐNG
// ==========================================================================
document.addEventListener("DOMContentLoaded", () => {
    checkBackendStatus();
    loadDocuments();
    setupUploadHandlers();
});

// Kiểm tra cấu hình API Key và trạng thái Online/Offline
async function checkBackendStatus() {
    try {
        const response = await fetch("/api/config");
        if (response.ok) {
            const data = await response.json();
            backendStatus.textContent = data.api_key_configured ? "Đã có API Key" : "Chưa có API Key";
            backendStatus.className = data.api_key_configured ? "badge success" : "badge";
            
            if (data.generator_mode === "ONLINE") {
                statusDot.className = "status-dot online";
                statusLabel.textContent = "Online (Gemini)";
            } else {
                statusDot.className = "status-dot offline";
                statusLabel.textContent = "Offline Fallback";
            }
        }
    } catch (e) {
        console.error("Lỗi kết nối tới backend:", e);
        backendStatus.textContent = "Lỗi kết nối";
        backendStatus.className = "badge danger";
        statusDot.className = "status-dot offline";
        statusLabel.textContent = "Mất kết nối";
    }
}

// Lưu API Key mới
saveKeyBtn.addEventListener("click", async () => {
    const key = apiKeyInput.value.trim();
    if (!key) {
        alert("Vui lòng nhập API Key.");
        return;
    }
    
    saveKeyBtn.disabled = true;
    saveKeyBtn.textContent = "Đang lưu...";
    
    try {
        const response = await fetch("/api/config", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ api_key: key })
        });
        
        if (response.ok) {
            alert("Đã cập nhật API Key thành công!");
            apiKeyInput.value = "";
            checkBackendStatus();
        } else {
            const err = await response.json();
            alert(`Lỗi: ${err.detail}`);
        }
    } catch (e) {
        alert("Lỗi kết nối khi lưu API Key.");
    } finally {
        saveKeyBtn.disabled = false;
        saveKeyBtn.textContent = "Lưu Key";
    }
});

// ==========================================================================
// 3. QUẢN LÝ TÀI LIỆU (UPLOAD & LIST DOCUMENTS)
// ==========================================================================

// Tải danh sách tài liệu từ database
async function loadDocuments() {
    try {
        const response = await fetch("/api/documents");
        if (response.ok) {
            const data = await response.json();
            const docs = data.documents;
            
            docCount.textContent = docs.length;
            
            if (docs.length === 0) {
                documentList.innerHTML = `<div class="empty-state">Chưa có tài liệu nào được nạp.</div>`;
                return;
            }
            
            documentList.innerHTML = docs.map(doc => `
                <div class="doc-item" title="${doc}">
                    <div class="doc-info" style="display: flex; align-items: center; gap: 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1;">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>
                        <span style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${doc}</span>
                    </div>
                    <button class="doc-delete-btn" onclick="deleteDocument('${doc.replace(/'/g, "\\'")}')" title="Xóa tài liệu này">
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path></svg>
                    </button>
                </div>
            `).join("");
        }
    } catch (e) {
        console.error("Lỗi khi tải danh sách tài liệu:", e);
    }
}

// Xóa một tài liệu cụ thể khỏi database
window.deleteDocument = async function(docName) {
    if (!confirm(`Bạn có chắc chắn muốn xóa tài liệu "${docName}" và tất cả vector tương ứng không?`)) {
        return;
    }
    
    try {
        const response = await fetch(`/api/documents/${encodeURIComponent(docName)}`, {
            method: "DELETE"
        });
        
        if (response.ok) {
            alert(`Đã xóa thành công tài liệu: ${docName}`);
            loadDocuments();
            checkBackendStatus();
        } else {
            const err = await response.json();
            alert(`Lỗi khi xóa tài liệu: ${err.detail}`);
        }
    } catch (e) {
        alert("Lỗi mạng khi xóa tài liệu.");
    }
};

// Thiết lập sự kiện Kéo-Thả file và Click chọn file
function setupUploadHandlers() {
    dropZone.addEventListener("click", () => fileInput.click());
    
    fileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            handleFileUpload(e.target.files[0]);
        }
    });
    
    // Drag Over
    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("dragover");
    });
    
    // Drag Leave
    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("dragover");
    });
    
    // Drop File
    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("dragover");
        if (e.dataTransfer.files.length > 0) {
            handleFileUpload(e.dataTransfer.files[0]);
        }
    });
}

// Thực hiện upload file lên server
async function handleFileUpload(file) {
    const formData = new FormData();
    formData.append("file", file);
    
    // Show Progress UI
    uploadProgress.style.display = "block";
    progressFill.style.width = "40%"; // Giả lập giai đoạn đang parse
    
    try {
        const response = await fetch("/api/documents/upload", {
            method: "POST",
            body: formData
        });
        
        if (response.ok) {
            progressFill.style.width = "100%";
            setTimeout(() => {
                uploadProgress.style.display = "none";
                alert(`Nạp thành công tài liệu: ${file.name}`);
                loadDocuments();
                checkBackendStatus(); // Cập nhật lại số lượng vector
            }, 300);
        } else {
            const err = await response.json();
            alert(`Lỗi khi nạp tài liệu: ${err.detail}`);
            uploadProgress.style.display = "none";
        }
    } catch (e) {
        alert("Lỗi mạng khi tải lên tài liệu.");
        uploadProgress.style.display = "none";
    } finally {
        fileInput.value = ""; // Reset input
    }
}

// Xóa sạch cơ sở dữ liệu
clearDbBtn.addEventListener("click", async () => {
    if (!confirm("Bạn có chắc chắn muốn xóa toàn bộ tài liệu và vector đã lưu trong database không? Việc này không thể hoàn tác.")) {
        return;
    }
    
    clearDbBtn.disabled = true;
    clearDbBtn.textContent = "Đang dọn dẹp...";
    
    try {
        const response = await fetch("/api/documents/clear", {
            method: "DELETE"
        });
        
        if (response.ok) {
            alert("Đã xóa sạch cơ sở dữ liệu thành công!");
            loadDocuments();
            checkBackendStatus();
            
            // Xóa hội thoại hiển thị trên màn hình
            chatMessages.innerHTML = `
                <div class="message bot-message">
                    <div class="message-avatar">🤖</div>
                    <div class="message-content">
                        <p>Đã dọn dẹp bộ nhớ cơ sở dữ liệu! Hãy nạp tài liệu mới để bắt đầu trò chuyện.</p>
                    </div>
                </div>
            `;
        } else {
            alert("Lỗi khi dọn dẹp database.");
        }
    } catch (e) {
        alert("Lỗi kết nối khi dọn dẹp.");
    } finally {
        clearDbBtn.disabled = false;
        clearDbBtn.innerHTML = `
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path><line x1="10" y1="11" x2="10" y2="17"></line><line x1="14" y1="11" x2="14" y2="17"></line></svg>
            Xóa sạch cơ sở dữ liệu
        `;
    }
});

// ==========================================================================
// 4. LOGIC HỘI THOẠI (CHAT WORKFLOW)
// ==========================================================================

chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const query = queryInput.value.trim();
    if (!query) return;
    
    // 1. Thêm tin nhắn của User lên UI
    addMessageToUI("user", query);
    queryInput.value = "";
    
    // 2. Tạo tin nhắn Bot tạm thời chứa trạng thái Đang suy nghĩ (Thinking...)
    const botMsgId = "bot-msg-" + Date.now();
    addMessageToUI("bot", `
        <div class="thinking-indicator">
            <div class="thinking-dot"></div>
            <div class="thinking-dot"></div>
            <div class="thinking-dot"></div>
        </div>
    `, botMsgId);
    
    scrollToBottom();
    
    // 3. Gọi API xử lý RAG
    const topK = parseInt(topKSelect.value) || 3;
    
    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: query, top_k: topK })
        });
        
        const botMessageElement = document.getElementById(botMsgId).querySelector(".message-content");
        
        if (response.ok) {
            const data = await response.json();
            
            // Render câu trả lời (Dùng hàm parseMarkdown tự viết)
            let formattedAnswer = parseMarkdown(data.answer);
            
            // Xây dựng giao diện trích dẫn nguồn
            if (data.sources && data.sources.length > 0) {
                const sourceToggleId = "source-toggle-" + botMsgId;
                const sourceListId = "source-list-" + botMsgId;
                
                let sourcesHtml = `
                    <div class="sources-container">
                        <button class="sources-toggle-btn" onclick="toggleSources('${sourceListId}')">
                            📄 Xem ${data.sources.length} nguồn trích dẫn
                        </button>
                        <div class="sources-list" id="${sourceListId}" style="display: none;">
                            ${data.sources.map((src, i) => `
                                <div class="source-card">
                                    <div class="source-card-header">
                                        <span>[Nguồn #${i+1}] ${src.doc_name}</span>
                                        <span class="source-score">Độ tương đồng: ${(src.score * 100).toFixed(1)}%</span>
                                    </div>
                                    <div class="source-snippet">${src.content}</div>
                                </div>
                            `).join("")}
                        </div>
                    </div>
                `;
                formattedAnswer += sourcesHtml;
            }
            
            botMessageElement.innerHTML = formattedAnswer;
        } else {
            const err = await response.json();
            botMessageElement.innerHTML = `<span style="color: var(--color-danger)">❌ Lỗi: ${err.detail}</span>`;
        }
    } catch (e) {
        const botMessageElement = document.getElementById(botMsgId).querySelector(".message-content");
        botMessageElement.innerHTML = `<span style="color: var(--color-danger)">❌ Lỗi mạng: Không thể kết nối tới server.</span>`;
    } finally {
        scrollToBottom();
    }
});

// Hàm thêm tin nhắn vào hộp thoại chat
function addMessageToUI(sender, content, msgId = null) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${sender}-message`;
    if (msgId) messageDiv.id = msgId;
    
    const avatar = sender === "user" ? "👤" : "🤖";
    
    messageDiv.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">${content}</div>
    `;
    
    chatMessages.appendChild(messageDiv);
}

// Bật tắt hiển thị nguồn tài liệu trích dẫn
window.toggleSources = function(elementId) {
    const list = document.getElementById(elementId);
    if (list.style.display === "none") {
        list.style.display = "flex";
    } else {
        list.style.display = "none";
    }
    scrollToBottom();
}

// Cuộn hộp chat xuống dòng cuối cùng
function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// ==========================================================================
// 5. TRÌNH PHÂN TÍCH MARKDOWN SIÊU NHẸ (MINI MARKDOWN PARSER)
// ==========================================================================
function parseMarkdown(text) {
    if (!text) return "";
    
    // Mã hóa ký tự HTML đặc biệt để tránh lỗi render và bảo mật (XSS prevention)
    let cleanText = text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
        
    // 1. Xử lý in đậm (**văn bản**)
    cleanText = cleanText.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
    
    // 2. Xử lý mã code inline (`code`)
    cleanText = cleanText.replace(/`(.*?)`/g, "<code>$1</code>");
    
    // 3. Xử lý danh sách gạch đầu dòng (liên tiếp các dòng bắt đầu bằng - hoặc *)
    // Tách dòng
    const lines = cleanText.split("\n");
    let inList = false;
    let processedLines = [];
    
    for (let line of lines) {
        const bulletMatch = line.match(/^\s*[-*]\s+(.*)$/);
        if (bulletMatch) {
            if (!inList) {
                processedLines.push("<ul>");
                inList = true;
            }
            processedLines.push(`<li>${bulletMatch[1]}</li>`);
        } else {
            if (inList) {
                processedLines.push("</ul>");
                inList = false;
            }
            processedLines.push(line);
        }
    }
    if (inList) {
        processedLines.push("</ul>");
    }
    
    // Gom lại thành chuỗi
    let htmlResult = processedLines.join("\n");
    
    // 4. Chia đoạn văn (các đoạn cách nhau bằng 2 dòng trống)
    const paragraphs = htmlResult.split(/\n{2,}/);
    return paragraphs.map(p => {
        const trimmed = p.trim();
        if (!trimmed) return "";
        if (trimmed.startsWith("<ul>") || trimmed.startsWith("<li>")) {
            return trimmed;
        }
        // Thay thế phím xuống dòng đơn bằng thẻ <br>
        return `<p>${trimmed.replace(/\n/g, "<br>")}</p>`;
    }).join("");
}
