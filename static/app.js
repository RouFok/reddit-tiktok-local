const generateBtn = document.getElementById("generateBtn");
const statusEl = document.getElementById("status");
const logsEl = document.getElementById("logs");
const previewEl = document.getElementById("preview");
const downloadBtn = document.getElementById("downloadBtn");

let pollTimer = null;

function setStatus(text, isError = false) {
  statusEl.textContent = `Status: ${text}`;
  statusEl.classList.toggle("error", isError);
}

function setLogs(lines) {
  logsEl.textContent = (lines || []).join("\n");
  logsEl.scrollTop = logsEl.scrollHeight;
}

function renderResult(data) {
  if (data.video_url) {
    previewEl.src = `${data.video_url}?t=${Date.now()}`;
    previewEl.style.display = "block";
  }
  if (data.download_url) {
    downloadBtn.href = data.download_url;
    downloadBtn.style.display = "inline-block";
  }
}

async function fetchStatus() {
  try {
    const res = await fetch("/status");
    const data = await res.json();

    setLogs(data.logs);
    if (data.status === "running") {
      setStatus(`running (${data.step})`);
      return;
    }
    if (data.status === "done") {
      setStatus("done");
      renderResult(data);
      stopPolling();
      generateBtn.disabled = false;
      return;
    }
    if (data.status === "error") {
      setStatus(`error - ${data.error || "unknown error"}`, true);
      stopPolling();
      generateBtn.disabled = false;
      return;
    }

    setStatus(data.status || "idle");
  } catch (err) {
    setStatus(`error - ${err.message}`, true);
    stopPolling();
    generateBtn.disabled = false;
  }
}

function startPolling() {
  stopPolling();
  pollTimer = setInterval(fetchStatus, 1000);
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

async function startGeneration() {
  generateBtn.disabled = true;
  previewEl.style.display = "none";
  previewEl.removeAttribute("src");
  downloadBtn.style.display = "none";
  setStatus("starting...");
  setLogs([]);

  try {
    const res = await fetch("/generate", { method: "POST" });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      throw new Error(data.error || "Failed to start generation.");
    }
    setStatus("running");
    startPolling();
    fetchStatus();
  } catch (err) {
    setStatus(`error - ${err.message}`, true);
    generateBtn.disabled = false;
  }
}

generateBtn.addEventListener("click", startGeneration);
fetchStatus();
