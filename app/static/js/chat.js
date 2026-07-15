/**
 * College Admission Agent — Chat Interface JavaScript
 */

document.addEventListener("DOMContentLoaded", () => {

  // ── DOM References ────────────────────────────────────────
  const chatInput      = document.getElementById("chatInput");
  const sendBtn        = document.getElementById("sendBtn");
  const chatMessages   = document.getElementById("chatMessages");
  const typingIndicator= document.getElementById("typingIndicator");
  const chatLangSelect = document.getElementById("chatLangSelect");
  const clearChatBtn   = document.getElementById("clearChatBtn");
  const sidebarFileInput = document.getElementById("sidebarFileInput");
  const sidebarUploadZone= document.getElementById("sidebarUploadZone");
  const sidebarDocList = document.getElementById("sidebarDocList");
  const chatStatusBadge= document.getElementById("chatStatusBadge");
  const sidebarStatus  = document.getElementById("sidebarStatus");

  let isSending = false;

  // ── Language ─────────────────────────────────────────────
  const savedLang = localStorage.getItem("eu-lang") || "en";
  if (chatLangSelect) chatLangSelect.value = savedLang;

  if (chatLangSelect) {
    chatLangSelect.addEventListener("change", () => {
      localStorage.setItem("eu-lang", chatLangSelect.value);
    });
  }

  function getLang() {
    return (chatLangSelect ? chatLangSelect.value : localStorage.getItem("eu-lang")) || "en";
  }

  // ── Auto-resize textarea ──────────────────────────────────
  if (chatInput) {
    chatInput.addEventListener("input", () => {
      chatInput.style.height = "auto";
      chatInput.style.height = Math.min(chatInput.scrollHeight, 140) + "px";
    });

    chatInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });
  }

  if (sendBtn) sendBtn.addEventListener("click", sendMessage);

  // ── Clear chat ────────────────────────────────────────────
  if (clearChatBtn) {
    clearChatBtn.addEventListener("click", async () => {
      if (!confirm("Clear the entire conversation history?")) return;
      await fetch("/api/history/clear", { method: "POST" });
      // Remove all messages except welcome
      document.querySelectorAll(".message-row:not(#welcomeMsg)").forEach(el => el.remove());
      showToast("Conversation cleared", "info");
    });
  }

  // ── File upload (sidebar) ─────────────────────────────────
  initDragDrop(sidebarUploadZone, sidebarFileInput, null, sidebarDocList);
  refreshDocList(sidebarDocList);

  // ── Status check ─────────────────────────────────────────
  checkChatStatus();
  setInterval(checkChatStatus, 30000);

  async function checkChatStatus() {
    try {
      const res  = await fetch("/api/status");
      const data = await res.json();
      if (chatStatusBadge) {
        if (data.rag_ready) {
          chatStatusBadge.innerHTML = `<i class="bi bi-circle-fill me-1" style="font-size:7px"></i>RAG Ready`;
          chatStatusBadge.className = "badge rounded-pill bg-success-soft text-success small ms-2";
        } else if (data.api_configured) {
          chatStatusBadge.innerHTML = `<i class="bi bi-circle-fill me-1" style="font-size:7px"></i>Online`;
          chatStatusBadge.className = "badge rounded-pill bg-warning-soft text-warning small ms-2";
        } else {
          chatStatusBadge.innerHTML = `<i class="bi bi-circle-fill me-1" style="font-size:7px"></i>Demo Mode`;
          chatStatusBadge.className = "badge rounded-pill bg-warning-soft text-warning small ms-2";
        }
      }
      if (sidebarStatus) {
        sidebarStatus.innerHTML = data.rag_ready
          ? `<span class="text-success small"><i class="bi bi-check-circle me-1"></i>RAG Active · ${data.doc_count} doc(s)</span>`
          : `<span class="text-warning small"><i class="bi bi-exclamation-triangle me-1"></i>Upload docs to enable RAG</span>`;
      }
    } catch (e) {}
  }

  // ── Send Message ──────────────────────────────────────────
  async function sendMessage() {
    if (isSending) return;
    const text = chatInput ? chatInput.value.trim() : "";
    if (!text) return;

    isSending = true;
    chatInput.value = "";
    chatInput.style.height = "auto";
    sendBtn.disabled = true;

    appendUserMessage(text);
    showTyping(true);
    scrollToBottom();

    try {
      const res  = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, language: getLang() }),
      });
      const data = await res.json();
      showTyping(false);

      if (data.error) {
        appendAIMessage("⚠️ " + data.error, [], "error");
      } else {
        appendAIMessage(data.answer, data.sources || [], data.mode);
      }
    } catch (e) {
      showTyping(false);
      appendAIMessage("⚠️ Network error. Please check your connection and try again.", [], "error");
    }

    isSending = false;
    sendBtn.disabled = false;
    scrollToBottom();
  }

  // ── Append user message ───────────────────────────────────
  function appendUserMessage(text) {
    const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const row = document.createElement("div");
    row.className = "message-row message-user";
    row.innerHTML = `
      <div class="msg-bubble msg-bubble-user">
        <div>${escapeHtml(text)}</div>
        <div class="msg-time text-end">${time}</div>
      </div>
      <div class="msg-avatar user-avatar"><i class="bi bi-person-fill"></i></div>`;
    chatMessages.appendChild(row);
  }

  // ── Append AI message ─────────────────────────────────────
  function appendAIMessage(text, sources, mode) {
    const time    = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const parsed  = typeof marked !== "undefined" ? marked.parse(text) : escapeHtml(text).replace(/\n/g, "<br>");
    const srcHtml = buildSourcesHtml(sources);
    const modeHtml = mode === "demo"
      ? `<div class="small mt-2 p-2 rounded bg-warning-soft text-warning">⚠️ Demo mode — configure IBM API key for full AI responses.</div>`
      : "";

    const row = document.createElement("div");
    row.className = "message-row message-ai";
    row.innerHTML = `
      <div class="msg-avatar"><i class="bi bi-robot"></i></div>
      <div class="msg-bubble msg-bubble-ai">
        <div class="msg-content">${parsed}</div>
        ${modeHtml}
        ${srcHtml}
        <div class="msg-time">${time}</div>
      </div>`;
    chatMessages.appendChild(row);
  }

  function buildSourcesHtml(sources) {
    if (!sources || sources.length === 0) return "";
    const chips = sources.map(s =>
      `<span class="source-chip" title="${escapeHtml(s.snippet || '')}">📄 ${escapeHtml(s.file)}${s.page ? ` (p.${s.page})` : ""}</span>`
    ).join("");
    return `<div class="sources-block"><div class="x-small text-muted fw-600 mb-1"><i class="bi bi-paperclip me-1"></i>Sources:</div>${chips}</div>`;
  }

  // ── Typing indicator ──────────────────────────────────────
  function showTyping(show) {
    if (!typingIndicator) return;
    if (show) {
      typingIndicator.classList.remove("d-none");
      scrollToBottom();
    } else {
      typingIndicator.classList.add("d-none");
    }
  }

  // ── Scroll helper ─────────────────────────────────────────
  function scrollToBottom() {
    if (chatMessages) {
      setTimeout(() => {
        chatMessages.scrollTop = chatMessages.scrollHeight;
      }, 50);
    }
  }

  // Initial scroll
  scrollToBottom();

  // ── Utility ───────────────────────────────────────────────
  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }
});

// ── Quick Question (called from inline onclick) ───────────────
function sendQuickQuestion(question) {
  const chatInput = document.getElementById("chatInput");
  if (chatInput) {
    chatInput.value = question;
    chatInput.dispatchEvent(new Event("input"));
    document.getElementById("sendBtn")?.click();
  }
}
window.sendQuickQuestion = sendQuickQuestion;
