// upload.js - preview, client-side checks, upload progress and job polling.
(function () {
  "use strict";
  const L = window.APP_LIMITS;
  const input = document.getElementById("file-input");
  const drop = document.getElementById("drop-zone");
  const grid = document.getElementById("preview-grid");
  const form = document.getElementById("upload-form");
  const submitBtn = document.getElementById("submit-btn");
  const clearBtn = document.getElementById("clear-btn");
  const clientErrors = document.getElementById("client-errors");
  const serverError = document.getElementById("server-error");
  const progressArea = document.getElementById("progress-area");
  const bar = document.getElementById("progress-bar");
  const label = document.getElementById("progress-label");
  const pct = document.getElementById("progress-pct");
  let files = [];
  let objectUrls = [];

  const ext = (name) => (name.includes(".") ? name.split(".").pop().toLowerCase() : "");
  const isAllowed = (f) => L.allowed.includes(ext(f.name));

  function setProgress(value, text) {
    const v = Math.max(0, Math.min(100, value));
    bar.style.width = v + "%";
    pct.textContent = Math.round(v) + "%";
    if (text) label.textContent = text;
  }

  function render() {
    objectUrls.forEach(URL.revokeObjectURL);
    objectUrls = [];
    grid.innerHTML = "";
    const problems = [];
    let bytes = 0;
    files.forEach((f) => {
      bytes += f.size;
      const tile = document.createElement("div");
      tile.className = "preview-tile";
      let warn = "";
      if (!isAllowed(f)) warn = "Unsupported format - will be rejected";
      else if (f.size > L.maxFileMB * 1024 * 1024) warn = "Larger than " + L.maxFileMB + " MB - will be rejected";
      if (warn) {
        tile.classList.add("invalid");
        problems.push(f.name + ": " + warn);
        const box = document.createElement("div");
        box.className = "preview-placeholder";
        box.textContent = "." + (ext(f.name) || "?");
        tile.appendChild(box);
      } else {
        const img = document.createElement("img");
        const u = URL.createObjectURL(f);
        objectUrls.push(u);
        img.src = u;
        img.alt = f.name;
        tile.appendChild(img);
      }
      const cap = document.createElement("div");
      cap.className = "preview-caption";
      cap.textContent = f.name;     // textContent: filenames are never interpreted as HTML
      cap.title = warn || f.name;
      tile.appendChild(cap);
      grid.appendChild(tile);
    });
    if (files.length > L.maxFiles) problems.unshift("You selected " + files.length + " files; the limit is " + L.maxFiles + " per request.");
    if (bytes > L.maxRequestMB * 1024 * 1024) problems.unshift("Total size " + (bytes / 1048576).toFixed(1) + " MB exceeds the " + L.maxRequestMB + " MB request limit.");
    document.getElementById("preview-count").textContent = files.length;
    document.getElementById("preview-size").textContent = files.length ? (bytes / 1048576).toFixed(2) + " MB total" : "";
    clientErrors.classList.toggle("d-none", problems.length === 0);
    clientErrors.innerHTML = "";
    problems.forEach((p) => { const d = document.createElement("div"); d.textContent = p; clientErrors.appendChild(d); });
    const blocking = files.length === 0 || files.length > L.maxFiles || bytes > L.maxRequestMB * 1024 * 1024;
    submitBtn.disabled = blocking;
    clearBtn.disabled = files.length === 0;
  }

  function addFiles(list) {
    files = files.concat(Array.from(list));
    serverError.classList.add("d-none");
    render();
  }

  document.getElementById("browse-btn").addEventListener("click", () => input.click());
  input.addEventListener("change", () => { addFiles(input.files); input.value = ""; });
  clearBtn.addEventListener("click", () => { files = []; render(); });
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("hover"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("hover"); }));
  drop.addEventListener("drop", (e) => addFiles(e.dataTransfer.files));

  function showError(msg) {
    serverError.textContent = msg;
    serverError.classList.remove("d-none");
    progressArea.classList.add("d-none");
    submitBtn.disabled = false;
  }

  function poll(jobId, url) {
    fetch("/api/jobs/" + jobId).then((r) => r.json()).then((j) => {
      if (j.status === "done") { setProgress(100, "Done - opening results…"); window.location = url; return; }
      if (j.status === "failed" || j.status === "interrupted") { showError("Job failed: " + (j.error || j.status)); return; }
      if (j.status === "queued") setProgress(0, "Waiting for the model (another job is running)…");
      else setProgress(j.total ? (100 * j.processed) / j.total : 100, "Classifying " + j.processed + " / " + j.total + " images");
      setTimeout(() => poll(jobId, url), 400);
    }).catch(() => setTimeout(() => poll(jobId, url), 1000));
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    if (!files.length) return;
    const fd = new FormData();
    files.forEach((f) => fd.append("images", f, f.name));
    fd.append("batch_size", document.getElementById("batch-size").value);
    submitBtn.disabled = true;
    serverError.classList.add("d-none");
    progressArea.classList.remove("d-none");
    bar.classList.remove("bg-success");
    setProgress(0, "Uploading " + files.length + " file(s)…");

    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/classify");
    xhr.upload.onprogress = (ev) => {
      if (ev.lengthComputable) setProgress((100 * ev.loaded) / ev.total, "Uploading… " + (ev.loaded / 1048576).toFixed(1) + " MB");
    };
    xhr.onload = () => {
      let data = {};
      try { data = JSON.parse(xhr.responseText); } catch (err) { /* non-JSON */ }
      if (xhr.status === 202) { bar.classList.add("bg-success"); setProgress(0, "Upload complete - classifying…"); poll(data.job_id, data.url); }
      else showError(data.error || ("Upload failed (HTTP " + xhr.status + ")"));
    };
    xhr.onerror = () => showError("Network error - is the application still running and reachable?");
    xhr.send(fd);
  });
})();
