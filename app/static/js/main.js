/**
 * College Admission Agent — Main JavaScript
 * Theme toggle, status check, global utilities
 */

// ── Theme Management ─────────────────────────────────────────
const THEME_KEY = "eu-theme";

function applyTheme(theme) {
  document.documentElement.setAttribute("data-bs-theme", theme);
  const icon = document.getElementById("themeIcon");
  if (icon) {
    icon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
  }
  localStorage.setItem(THEME_KEY, theme);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-bs-theme") || "light";
  applyTheme(current === "dark" ? "light" : "dark");
}

// Apply saved theme immediately
(function () {
  const saved = localStorage.getItem(THEME_KEY) || "light";
  applyTheme(saved);
})();

document.addEventListener("DOMContentLoaded", () => {
  const toggleBtn = document.getElementById("themeToggle");
  if (toggleBtn) toggleBtn.addEventListener("click", toggleTheme);

  // Sync language selector across pages
  const globalLang = document.getElementById("globalLangSelect");
  if (globalLang) {
    const savedLang = localStorage.getItem("eu-lang") || "en";
    globalLang.value = savedLang;
    globalLang.addEventListener("change", () => {
      localStorage.setItem("eu-lang", globalLang.value);
    });
  }

  // Status check
  fetchStatus();
});

// ── API Status Check ─────────────────────────────────────────
async function fetchStatus() {
  try {
    const res  = await fetch("/api/status");
    const data = await res.json();
    const badge = document.getElementById("navStatusBadge");
    if (badge) {
      if (data.rag_ready) {
        badge.textContent = "✓ RAG Ready";
        badge.className = "badge rounded-pill status-badge ready";
      } else if (data.api_configured) {
        badge.textContent = "⚡ No Docs";
        badge.className = "badge rounded-pill status-badge demo";
      } else {
        badge.textContent = "⚠ Demo Mode";
        badge.className = "badge rounded-pill status-badge demo";
      }
    }
  } catch (e) {
    const badge = document.getElementById("navStatusBadge");
    if (badge) badge.textContent = "● Offline";
  }
}

// ── Toast Notification ───────────────────────────────────────
function showToast(message, type = "info") {
  const container = getOrCreateToastContainer();
  const id = "toast-" + Date.now();
  const icons = { success: "bi-check-circle-fill", danger: "bi-x-circle-fill",
                  warning: "bi-exclamation-triangle-fill", info: "bi-info-circle-fill" };
  const html = `
    <div id="${id}" class="toast align-items-center text-bg-${type} border-0 show mb-2" role="alert">
      <div class="d-flex">
        <div class="toast-body">
          <i class="bi ${icons[type] || 'bi-info-circle-fill'} me-2"></i>${message}
        </div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
      </div>
    </div>`;
  container.insertAdjacentHTML("beforeend", html);
  setTimeout(() => {
    const el = document.getElementById(id);
    if (el) el.remove();
  }, 4000);
}

function getOrCreateToastContainer() {
  let c = document.getElementById("toastContainer");
  if (!c) {
    c = document.createElement("div");
    c.id = "toastContainer";
    c.style.cssText = "position:fixed;top:70px;right:1rem;z-index:9999;min-width:280px";
    document.body.appendChild(c);
  }
  return c;
}

// ── File Upload Utility (shared) ─────────────────────────────
async function uploadFiles(files, progressEl, listEl) {
  const form = new FormData();
  for (const f of files) form.append("files[]", f);

  if (progressEl) {
    progressEl.innerHTML = `
      <div class="d-flex align-items-center gap-2 small text-primary mt-1">
        <div class="spinner-border spinner-border-sm"></div> Uploading & indexing…
      </div>`;
  }

  try {
    const res  = await fetch("/api/upload", { method: "POST", body: form });
    const data = await res.json();

    if (data.uploaded && data.uploaded.length) {
      showToast(`✅ ${data.uploaded.length} document(s) indexed!`, "success");
    }
    if (data.failed && data.failed.length) {
      data.failed.forEach(f => showToast(`❌ ${f.name}: ${f.reason}`, "danger"));
    }
    if (listEl) refreshDocList(listEl);
    if (progressEl) progressEl.innerHTML = "";

    // Refresh status
    setTimeout(fetchStatus, 1500);
  } catch (e) {
    showToast("Upload failed. Check console.", "danger");
    if (progressEl) progressEl.innerHTML = "";
  }
}

async function refreshDocList(listEl) {
  try {
    const res  = await fetch("/api/documents");
    const data = await res.json();
    if (!data.documents || data.documents.length === 0) {
      listEl.innerHTML = `<div class="x-small text-muted text-center" id="noDocsMsg">No documents uploaded yet</div>`;
      return;
    }
    listEl.innerHTML = data.documents.map(f => `
      <div class="uploaded-file-item">
        <i class="bi bi-file-earmark-text text-danger me-2"></i>
        <span class="small fw-500">${f.name}</span>
        <span class="ms-auto badge bg-${f.status === 'indexed' ? 'success' : 'warning'}-soft
                      text-${f.status === 'indexed' ? 'success' : 'warning'} small">
          ${f.status}
        </span>
      </div>`).join("");
  } catch (e) {}
}

// ── Drag & Drop ──────────────────────────────────────────────
function initDragDrop(zoneEl, inputEl, progressEl, listEl) {
  if (!zoneEl) return;
  ["dragenter", "dragover"].forEach(e => {
    zoneEl.addEventListener(e, ev => { ev.preventDefault(); zoneEl.classList.add("dragover"); });
  });
  ["dragleave", "drop"].forEach(e => {
    zoneEl.addEventListener(e, ev => { ev.preventDefault(); zoneEl.classList.remove("dragover"); });
  });
  zoneEl.addEventListener("drop", ev => {
    const files = ev.dataTransfer?.files;
    if (files?.length) uploadFiles(files, progressEl, listEl);
  });
  if (inputEl) {
    inputEl.addEventListener("change", () => {
      if (inputEl.files?.length) uploadFiles(inputEl.files, progressEl, listEl);
    });
  }
}

// Expose globally
window.showToast      = showToast;
window.uploadFiles    = uploadFiles;
window.refreshDocList = refreshDocList;
window.initDragDrop   = initDragDrop;
window.fetchStatus    = fetchStatus;
