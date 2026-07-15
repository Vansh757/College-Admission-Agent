/**
 * College Admission Agent — Dashboard JavaScript
 */

document.addEventListener("DOMContentLoaded", () => {

  // ── Status / Stats ────────────────────────────────────────
  loadDashboardStats();

  const refreshBtn = document.getElementById("refreshDashboard");
  if (refreshBtn) {
    refreshBtn.addEventListener("click", () => {
      loadDashboardStats();
      showToast("Dashboard refreshed", "info");
    });
  }

  async function loadDashboardStats() {
    try {
      const res  = await fetch("/api/stats");
      const data = await res.json();
      updateStatusPills(data);
    } catch (e) {}
  }

  function updateStatusPills(data) {
    const setStatus = (id, ready) => {
      const el = document.getElementById(id);
      if (!el) return;
      if (ready) {
        el.className = "status-pill ready";
        el.querySelector("i").style.color = "var(--success)";
      } else {
        el.className = "status-pill";
      }
    };
    setStatus("pillRag",   data.rag_ready);
    setStatus("pillApi",   data.rag_ready || false);
    setStatus("pillVs",    data.doc_count > 0);
    setStatus("pillModel", data.rag_ready);

    const ariaStatusText = document.getElementById("ariaStatusText");
    if (ariaStatusText) {
      if (data.rag_ready) {
        ariaStatusText.innerHTML = `<span class="text-success small"><i class="bi bi-circle-fill me-1" style="font-size:8px"></i>Active · ${data.doc_count} document(s) indexed</span>`;
      } else if (data.doc_count > 0) {
        ariaStatusText.innerHTML = `<span class="text-warning small"><i class="bi bi-exclamation-circle me-1"></i>Docs indexed — Configure IBM API key</span>`;
      } else {
        ariaStatusText.innerHTML = `<span class="text-warning small"><i class="bi bi-exclamation-circle me-1"></i>Demo Mode — Upload docs &amp; configure API</span>`;
      }
    }
  }

  // ── Upload Zone ───────────────────────────────────────────
  const uploadZone   = document.getElementById("uploadZone");
  const fileInput    = document.getElementById("fileInput");
  const uploadProgress = document.getElementById("uploadProgress");
  const uploadedList = document.getElementById("uploadedList");

  initDragDrop(uploadZone, fileInput, uploadProgress, uploadedList);

  // ── Course Search ─────────────────────────────────────────
  const courseSearch = document.getElementById("courseSearch");
  const coursesTable = document.getElementById("coursesTable");

  if (courseSearch && coursesTable) {
    courseSearch.addEventListener("input", () => {
      const q = courseSearch.value.toLowerCase();
      coursesTable.querySelectorAll("tbody tr").forEach(row => {
        row.style.display = row.textContent.toLowerCase().includes(q) ? "" : "none";
      });
    });
  }

  // ── Eligibility Checker ───────────────────────────────────
  const checkEligBtn = document.getElementById("checkEligBtn");
  if (checkEligBtn) {
    checkEligBtn.addEventListener("click", checkEligibility);
  }

  function checkEligibility() {
    const program  = document.getElementById("eligProgram")?.value;
    const marksVal = parseFloat(document.getElementById("eligMarks")?.value || "0");
    const stream   = document.getElementById("eligStream")?.value;
    const category = document.getElementById("eligCategory")?.value;
    const result   = document.getElementById("eligResult");
    if (!result) return;

    if (!program || !marksVal || !stream) {
      result.innerHTML = `<div class="alert alert-warning small py-2">Please fill in all fields to check eligibility.</div>`;
      return;
    }

    // Eligibility rules matrix
    const rules = {
      "B.Tech CSE":     { streams: ["PCM"], minGeneral: 75, minSCST: 65, exam: "JEE Main / CUET / UET" },
      "B.Tech ECE":     { streams: ["PCM"], minGeneral: 70, minSCST: 60, exam: "JEE Main / UET" },
      "B.Tech Civil":   { streams: ["PCM"], minGeneral: 65, minSCST: 55, exam: "JEE Main / UET" },
      "B.Sc Data Science": { streams: ["PCM","PCB"], minGeneral: 70, minSCST: 60, exam: "CUET / UET" },
      "BBA":            { streams: ["PCM","PCB","Commerce","Arts"], minGeneral: 60, minSCST: 50, exam: "CUET / UET" },
      "MBA":            { streams: ["Graduation"], minGeneral: 50, minSCST: 45, exam: "CAT / MAT / XAT" },
      "LLB":            { streams: ["PCM","PCB","Commerce","Arts"], minGeneral: 50, minSCST: 40, exam: "CLAT / CUET" },
    };

    const rule = rules[program];
    if (!rule) {
      result.innerHTML = `<div class="alert alert-info small py-2">Program data not available. <a href="/chat">Ask ARIA</a>.</div>`;
      return;
    }

    const isRelaxed = ["SC","ST","PwD"].includes(category);
    const minRequired = isRelaxed ? rule.minSCST : rule.minGeneral;
    const streamOk = rule.streams.includes(stream);
    const marksOk  = marksVal >= minRequired;

    let verdict, alertClass;
    if (!streamOk) {
      verdict = `❌ <strong>Not Eligible</strong> — ${program} requires stream: ${rule.streams.join(" / ")}. Your stream (${stream}) does not qualify.`;
      alertClass = "alert-danger";
    } else if (marksOk) {
      verdict = `✅ <strong>Eligible!</strong> — You meet the requirements for <strong>${program}</strong>. 
                 Required: ${minRequired}% · Your marks: ${marksVal}%.
                 Entrance exam required: <strong>${rule.exam}</strong>.`;
      alertClass = "alert-success";
    } else {
      const gap = (minRequired - marksVal).toFixed(1);
      verdict = `⚠️ <strong>Conditionally Not Eligible</strong> — You need <strong>${minRequired}%</strong> 
                 for ${program} (${category} category). Your marks: ${marksVal}% — short by ${gap}%.
                 Consider other programs or improvement options.`;
      alertClass = "alert-warning";
    }

    result.innerHTML = `
      <div class="alert ${alertClass} small py-2 mb-2">${verdict}</div>
      <div class="small text-muted">
        <i class="bi bi-chat-dots me-1 text-primary"></i>
        <a href="/chat">Ask ARIA for personalized guidance and alternative programs.</a>
      </div>`;
  }

  // ── Clear History Button (dashboard) ─────────────────────
  const clearHistoryBtn = document.getElementById("clearHistoryBtn");
  if (clearHistoryBtn) {
    clearHistoryBtn.addEventListener("click", async () => {
      await fetch("/api/history/clear", { method: "POST" });
      const list = document.getElementById("recentQueriesList");
      if (list) list.innerHTML = `<p class="text-muted small mb-0">No queries yet. <a href="/chat">Start chatting!</a></p>`;
      showToast("History cleared", "info");
    });
  }

});
