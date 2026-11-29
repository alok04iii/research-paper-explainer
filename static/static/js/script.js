/**
 * script.js — Research Paper Explainer Frontend Logic
 *
 * Handles:
 *   - PDF file selection and upload to /api/upload
 *   - Displaying document info after successful processing
 *   - Sending questions to /api/ask and rendering answers
 *   - Basic Markdown rendering for answer text
 *   - Loading / error states
 *   - About modal toggle
 *   - Pipeline reset via /api/reset
 */

"use strict";

// ============================================================
// Element references
// ============================================================

const browseBtn          = document.getElementById("browse-btn");
const pdfInput           = document.getElementById("pdf-input");
const fileNameDisplay    = document.getElementById("file-name-display");
const uploadForm         = document.getElementById("upload-form");
const uploadBtn          = document.getElementById("upload-btn");

const docStatusArea      = document.getElementById("doc-status-area");
const statusDot          = document.getElementById("status-indicator");
const statusText         = document.getElementById("status-text");
const docInfoCard        = document.getElementById("doc-info-card");
const infoFilename       = document.getElementById("info-filename");
const infoSize           = document.getElementById("info-size");
const infoPages          = document.getElementById("info-pages");
const infoChunks         = document.getElementById("info-chunks");
const infoVectors        = document.getElementById("info-vectors");

const papersListSection  = document.getElementById("papers-list-section");
const papersList         = document.getElementById("papers-list");
const resetBtn           = document.getElementById("reset-btn");

const preUploadNotice    = document.getElementById("pre-upload-notice");
const qaSection          = document.getElementById("qa-section");
const exampleQuestions   = document.getElementById("example-questions");
const conversation       = document.getElementById("conversation");
const clearRow           = document.getElementById("clear-row");
const clearBtn           = document.getElementById("clear-btn");

const questionInput      = document.getElementById("question-input");
const charCount          = document.getElementById("char-count");
const askBtn             = document.getElementById("ask-btn");

const aboutLink          = document.getElementById("about-link");
const aboutModal         = document.getElementById("about-modal");
const modalCloseBtn      = document.getElementById("modal-close-btn");

// ============================================================
// State
// ============================================================

let paperReady    = false;   // True once at least one paper is indexed
let isAsking      = false;   // Prevents duplicate ask requests
let isUploading   = false;   // Prevents duplicate upload requests

// ============================================================
// Status dot helpers
// ============================================================

function setStatus(state, message) {
    statusDot.className  = "status-dot " + state; // "processing" | "ready" | "error" | ""
    statusText.textContent = message;
}

// ============================================================
// File selection
// ============================================================

browseBtn.addEventListener("click", () => pdfInput.click());

pdfInput.addEventListener("change", () => {
    const file = pdfInput.files[0];
    if (file) {
        fileNameDisplay.textContent = file.name;
        uploadBtn.disabled = false;
    } else {
        fileNameDisplay.textContent = "No file selected";
        uploadBtn.disabled = true;
    }
});

// ============================================================
// PDF Upload
// ============================================================

uploadForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    if (isUploading) return;
    const file = pdfInput.files[0];
    if (!file) {
        alert("Please select a PDF file first.");
        return;
    }

    isUploading   = true;
    uploadBtn.disabled  = true;
    browseBtn.disabled  = true;

    // Show status area and set processing state
    docStatusArea.classList.remove("hidden");
    setStatus("processing", "Uploading document...");
    docInfoCard.classList.add("hidden");

    const formData = new FormData();
    formData.append("pdf_file", file);

    try {
        // Update status text as the backend works through stages
        setTimeout(() => {
            if (isUploading) setStatus("processing", "Extracting text from PDF...");
        }, 800);
        setTimeout(() => {
            if (isUploading) setStatus("processing", "Generating embeddings...");
        }, 2500);
        setTimeout(() => {
            if (isUploading) setStatus("processing", "Building FAISS index...");
        }, 5000);

        const response = await fetch("/api/upload", {
            method: "POST",
            body:   formData
        });

        const data = await response.json();

        if (!response.ok || data.error) {
            throw new Error(data.error || "Upload failed. Please try again.");
        }

        // Success — populate document info card
        setStatus("ready", "Document ready");
        docInfoCard.classList.remove("hidden");

        infoFilename.textContent = data.original_name  || data.file_name;
        infoSize.textContent     = data.file_size_kb   ? data.file_size_kb + " KB" : "—";
        infoPages.textContent    = data.total_pages    ?? "—";
        infoChunks.textContent   = data.total_chunks   ?? "—";
        infoVectors.textContent  = data.total_vectors  ?? "—";

        // Refresh the papers list
        await refreshPapersList();

        // Show reset button and unlock the Q&A section
        resetBtn.classList.remove("hidden");
        enableQASection();

    } catch (err) {
        setStatus("error", "Processing failed");
        docInfoCard.classList.add("hidden");
        alert("Error: " + err.message);
    } finally {
        isUploading        = false;
        uploadBtn.disabled = false;
        browseBtn.disabled = false;
        // Clear the file input so the same file can be re-selected if needed
        pdfInput.value     = "";
        fileNameDisplay.textContent = "No file selected";
        uploadBtn.disabled = true;
    }
});

// ============================================================
// Papers list
// ============================================================

async function refreshPapersList() {
    try {
        const res  = await fetch("/api/status");
        const data = await res.json();

        if (data.papers && data.papers.length > 0) {
            papersListSection.classList.remove("hidden");
            papersList.innerHTML = "";
            data.papers.forEach(p => {
                const li = document.createElement("li");
                li.innerHTML =
                    `<span class="paper-id-badge">${escapeHtml(p.paper_id)}</span>` +
                    `${escapeHtml(p.file_name)} ` +
                    `<span style="color:#888;">(${p.total_pages} pages)</span>`;
                papersList.appendChild(li);
            });
            paperReady = data.ready;
        }
    } catch (_) {
        // Non-critical — just skip the list update
    }
}

// ============================================================
// Q&A section visibility
// ============================================================

function enableQASection() {
    paperReady = true;
    preUploadNotice.classList.add("hidden");
    qaSection.classList.remove("hidden");
    exampleQuestions.classList.remove("hidden");
}

// ============================================================
// Example question buttons
// ============================================================

document.querySelectorAll(".example-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        questionInput.value = btn.dataset.q;
        updateCharCount();
        questionInput.focus();
    });
});

// ============================================================
// Character counter
// ============================================================

function updateCharCount() {
    charCount.textContent = questionInput.value.length + " / 2000";
}

questionInput.addEventListener("input", updateCharCount);

// Allow Ctrl+Enter to submit
questionInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        askBtn.click();
    }
});

// ============================================================
// Ask Question
// ============================================================

askBtn.addEventListener("click", async () => {
    if (isAsking) return;

    const question = questionInput.value.trim();
    if (!question) {
        questionInput.focus();
        return;
    }
    if (!paperReady) {
        alert("Please upload a research paper first.");
        return;
    }

    isAsking          = true;
    askBtn.disabled   = true;
    questionInput.disabled = true;

    // Hide example questions after first real question
    exampleQuestions.classList.add("hidden");

    // Append the user question to the conversation
    appendQuestion(question);
    questionInput.value = "";
    updateCharCount();

    // Show "Generating answer..." indicator
    const loadingEl = appendGenerating();
    scrollConversation();

    try {
        const response = await fetch("/api/ask", {
            method:  "POST",
            headers: { "Content-Type": "application/json" },
            body:    JSON.stringify({ question, top_k: 3 })
        });

        const data = await response.json();
        loadingEl.remove();

        if (!response.ok || data.error) {
            appendError(data.error || "Failed to generate an answer. Please try again.");
        } else {
            appendAnswer(data.answer, data.sources || []);
        }

    } catch (err) {
        loadingEl.remove();
        appendError("Network error. Please check your connection and try again.");
    } finally {
        isAsking               = false;
        askBtn.disabled        = false;
        questionInput.disabled = false;
        questionInput.focus();
        clearRow.classList.remove("hidden");
        scrollConversation();
    }
});

// ============================================================
// Conversation rendering helpers
// ============================================================

function appendQuestion(text) {
    const wrapper = document.createElement("div");
    wrapper.className = "entry-question";
    wrapper.innerHTML =
        `<span class="entry-label user-label">You</span>` +
        `<div class="question-text">${escapeHtml(text)}</div>`;
    conversation.appendChild(wrapper);
}

function appendGenerating() {
    const el = document.createElement("div");
    el.className = "generating-indicator";
    el.textContent = "Generating answer…";
    conversation.appendChild(el);
    return el;
}

function appendAnswer(markdownText, sources) {
    const wrapper = document.createElement("div");
    wrapper.className = "entry-question";

    const label = document.createElement("span");
    label.className  = "entry-label assistant-label";
    label.textContent = "Answer";

    const answerDiv = document.createElement("div");
    answerDiv.className = "answer-text";
    answerDiv.innerHTML = renderMarkdown(markdownText);

    wrapper.appendChild(label);
    wrapper.appendChild(answerDiv);

    // Append source citations if available
    if (sources && sources.length > 0) {
        const sourcesEl = renderSources(sources);
        wrapper.appendChild(sourcesEl);
    }

    conversation.appendChild(wrapper);
}

function appendError(message) {
    const wrapper = document.createElement("div");
    wrapper.className = "entry-question";
    wrapper.innerHTML =
        `<span class="entry-label" style="color:#b33030;">Error</span>` +
        `<div class="answer-text" style="border-left-color:#b33030; color:#b33030;">${escapeHtml(message)}</div>`;
    conversation.appendChild(wrapper);
}

function renderSources(sources) {
    const container = document.createElement("div");
    container.className = "sources-container";

    const label = document.createElement("div");
    label.className   = "sources-label";
    label.textContent = "Sources Retrieved";
    container.appendChild(label);

    sources.forEach(src => {
        const item = document.createElement("div");
        item.className = "source-item";

        const meta = document.createElement("div");
        meta.className = "source-meta";
        meta.textContent =
            `${src.file_name}  ·  Page ${src.page_number}  ·  Chunk #${src.chunk_id}`;

        const snippet = document.createElement("div");
        snippet.className   = "source-snippet";
        snippet.textContent = `"${src.snippet}…"`;

        item.appendChild(meta);
        item.appendChild(snippet);
        container.appendChild(item);
    });

    return container;
}

function scrollConversation() {
    conversation.scrollTop = conversation.scrollHeight;
}

// ============================================================
// Clear conversation
// ============================================================

clearBtn.addEventListener("click", () => {
    conversation.innerHTML = "";
    clearRow.classList.add("hidden");
    exampleQuestions.classList.remove("hidden");
});

// ============================================================
// Reset pipeline
// ============================================================

resetBtn.addEventListener("click", async () => {
    if (!confirm("This will remove all uploaded papers and reset the system. Continue?")) return;

    try {
        await fetch("/api/reset", { method: "POST" });
    } catch (_) {
        // Ignore network errors during reset
    }

    // Reset UI to initial state
    paperReady = false;

    docInfoCard.classList.add("hidden");
    papersListSection.classList.add("hidden");
    papersList.innerHTML = "";
    resetBtn.classList.add("hidden");
    setStatus("", "Idle");

    preUploadNotice.classList.remove("hidden");
    qaSection.classList.add("hidden");
    conversation.innerHTML = "";
    clearRow.classList.add("hidden");
    exampleQuestions.classList.remove("hidden");

    pdfInput.value       = "";
    fileNameDisplay.textContent = "No file selected";
    uploadBtn.disabled   = true;
    questionInput.value  = "";
    updateCharCount();
});

// ============================================================
// About modal
// ============================================================

aboutLink.addEventListener("click", (e) => {
    e.preventDefault();
    aboutModal.classList.remove("hidden");
});

modalCloseBtn.addEventListener("click", () => {
    aboutModal.classList.add("hidden");
});

aboutModal.addEventListener("click", (e) => {
    if (e.target === aboutModal) {
        aboutModal.classList.add("hidden");
    }
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        aboutModal.classList.add("hidden");
    }
});

// ============================================================
// Markdown renderer (lightweight, no external library)
// Handles: headings, bold, italic, inline code, code blocks,
//          unordered lists, ordered lists, blockquotes, paragraphs.
// ============================================================

function renderMarkdown(text) {
    if (!text) return "";

    let html = escapeHtml(text);

    // Code blocks (``` ... ```)
    html = html.replace(/```[\w]*\n?([\s\S]*?)```/g, (_, code) => {
        return `<pre><code>${code.trim()}</code></pre>`;
    });

    // Inline code (`code`)
    html = html.replace(/`([^`\n]+)`/g, "<code>$1</code>");

    // Bold (**text** or __text__)
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    html = html.replace(/__(.+?)__/g, "<strong>$1</strong>");

    // Italic (*text* or _text_)
    html = html.replace(/\*(.+?)\*/g, "<em>$1</em>");
    html = html.replace(/_([^_]+)_/g, "<em>$1</em>");

    // Headings (## Heading)
    html = html.replace(/^######\s+(.+)$/gm, "<h6>$1</h6>");
    html = html.replace(/^#####\s+(.+)$/gm,  "<h5>$1</h5>");
    html = html.replace(/^####\s+(.+)$/gm,   "<h4>$1</h4>");
    html = html.replace(/^###\s+(.+)$/gm,    "<h3>$1</h3>");
    html = html.replace(/^##\s+(.+)$/gm,     "<h2>$1</h2>");
    html = html.replace(/^#\s+(.+)$/gm,      "<h1>$1</h1>");

    // Blockquote (> text)
    html = html.replace(/^&gt;\s+(.+)$/gm, "<blockquote>$1</blockquote>");

    // Unordered list items (- item or * item)
    html = html.replace(/^[-*]\s+(.+)$/gm, "<li>$1</li>");
    html = html.replace(/(<li>.*<\/li>(\n|$))+/g, (match) => `<ul>${match}</ul>`);

    // Ordered list items (1. item)
    html = html.replace(/^\d+\.\s+(.+)$/gm, "<li>$1</li>");

    // Horizontal rule (--- or ***)
    html = html.replace(/^(---|\*\*\*)$/gm, "<hr>");

    // Paragraphs: wrap lines separated by blank lines
    html = html
        .split(/\n{2,}/)
        .map(block => {
            block = block.trim();
            if (!block) return "";
            // Don't wrap already-block-level elements
            if (/^<(h[1-6]|ul|ol|li|pre|blockquote|hr)/.test(block)) return block;
            // Replace single newlines within a paragraph with <br>
            return "<p>" + block.replace(/\n/g, "<br>") + "</p>";
        })
        .join("\n");

    return html;
}

// ============================================================
// Security helper — escape HTML to prevent XSS
// ============================================================

function escapeHtml(text) {
    return String(text)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

// ============================================================
// On page load — check if pipeline already has papers loaded
// (e.g. page refresh while server is still running)
// ============================================================

(async function initStatus() {
    try {
        const res  = await fetch("/api/status");
        const data = await res.json();

        if (data.ready && data.papers && data.papers.length > 0) {
            docStatusArea.classList.remove("hidden");
            setStatus("ready", "Document ready");
            resetBtn.classList.remove("hidden");
            await refreshPapersList();
            enableQASection();
        }
    } catch (_) {
        // Server not ready yet — that's fine, user will upload manually
    }
})();
