#!/usr/bin/env python3
"""
app.py - Flask web application for ResNet-50 image classification.

Identical in cpu-vm/ and gpu-vm/; the device comes from config.py.

Pages
  /                 upload one or many images (up to 100), preview, progress
  /jobs/<id>        results + summary dashboard for one classification job
  /history          previous classification and benchmark jobs
  /benchmark        run the 100-image benchmark (batch sizes 1/8/16/32)
  /system           device, model and live CPU/GPU utilisation

Jobs run one at a time in a single background worker thread so that two
requests never compete for the CPU/GPU and distort each other's timings.
"""
from __future__ import annotations

import json
import os
import queue
import re
import shutil
import tempfile
import threading
import time
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path

from flask import (Flask, abort, jsonify, render_template, request,
                   send_from_directory, url_for)
from jinja2 import Undefined
from PIL import Image, UnidentifiedImageError
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

import config
from benchmark import list_dataset, run_benchmark
from classifier import MODEL_NAME, DeviceError, ImageClassifier
from monitor import ResourceMonitor, snapshot
from pipeline import classify_items
from reports import (PREDICTION_FIELDS, load_expected_labels, prediction_rows,
                     write_csv)

JOBS_DIR = config.RESULTS_DIR / "jobs"
BENCH_DIR = config.RESULTS_DIR / "benchmarks"
for d in (JOBS_DIR, BENCH_DIR):
    d.mkdir(parents=True, exist_ok=True)

ID_RE = re.compile(r"^[0-9a-f]{32}$")
BENCH_ID_RE = re.compile(r"^\d{8}-\d{6}_(cpu|cuda)$")
BENCH_FILES = {"benchmark-results.csv", "predictions.csv",
               "performance-summary.txt", "benchmark.json"}
THUMB_RE = re.compile(r"^\d{1,3}\.jpg$")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = config.MAX_REQUEST_SIZE_MB * 1024 * 1024
app.config["MAX_FORM_PARTS"] = config.MAX_FILES_PER_REQUEST + 20
app.secret_key = os.urandom(32)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# =========================================================== model loading
STATE: dict = {"classifier": None, "error": None, "device_info": {}}


def load_model() -> None:
    print(f"[startup] Loading {MODEL_NAME} on device '{config.DEVICE}' ...", flush=True)
    try:
        clf = ImageClassifier(config.DEVICE)
        print(f"[startup] Model loaded in {clf.model_load_seconds:.3f}s on {clf.parameter_device}", flush=True)
        clf.warmup(config.SUPPORTED_BATCH_SIZES, config.WARMUP_ITERATIONS)
        print(f"[startup] Warm-up finished in {clf.warmup_seconds:.3f}s", flush=True)
        STATE["classifier"] = clf
        STATE["device_info"] = clf.device_info()
    except DeviceError as exc:
        STATE["error"] = str(exc)
        print(f"[startup] DEVICE ERROR: {exc}", flush=True)
    except Exception as exc:  # model download/loading problems
        STATE["error"] = f"Model loading failed: {exc.__class__.__name__}: {exc}"
        traceback.print_exc()


# ============================================================== job store
JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()
WORK_QUEUE: "queue.Queue[tuple]" = queue.Queue()


def job_dir(job_id: str) -> Path:
    return JOBS_DIR / job_id


def save_job(job: dict) -> None:
    d = job_dir(job["id"])
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "job.json.tmp"
    tmp.write_text(json.dumps(job, indent=2), encoding="utf-8")
    os.replace(tmp, d / "job.json")


def load_jobs_from_disk() -> None:
    for f in JOBS_DIR.glob("*/job.json"):
        try:
            job = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if job.get("status") in ("queued", "running"):
            job["status"] = "interrupted"
            job["error"] = "The server restarted before this job finished."
        JOBS[job["id"]] = job


def update_job(job: dict, **changes) -> None:
    with JOBS_LOCK:
        job.update(changes)
        save_job(job)


def worker_loop() -> None:
    while True:
        kind, job, payload = WORK_QUEUE.get()
        try:
            if kind == "classify":
                run_classification_job(job, *payload)
            elif kind == "benchmark":
                run_benchmark_job(job, *payload)
        except Exception as exc:  # never let the worker thread die
            traceback.print_exc()
            update_job(job, status="failed", finished_at=now_iso(),
                       error=f"{exc.__class__.__name__}: {exc}")
        finally:
            WORK_QUEUE.task_done()


# ======================================================= upload handling
def allowed_extension(filename: str) -> str | None:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext if ext in config.ALLOWED_EXTENSIONS else None


def save_upload(storage, dest: Path) -> int:
    """Stream an upload to disk, enforcing the per-file size limit."""
    limit = config.MAX_FILE_SIZE_MB * 1024 * 1024
    size = 0
    with open(dest, "wb") as out:
        while True:
            chunk = storage.stream.read(64 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > limit:
                raise ValueError(f"file is larger than the {config.MAX_FILE_SIZE_MB} MB per-image limit")
            out.write(chunk)
    return size


def validate_image(path: Path) -> None:
    """Make sure the file really is a JPEG/PNG image (content, not just name).
    Uploaded content is only ever decoded by Pillow, never executed."""
    with Image.open(path) as img:
        if img.format not in config.ALLOWED_PIL_FORMATS:
            raise ValueError(f"file content is {img.format or 'unknown'}, not JPEG/PNG")
        img.verify()


def describe_rejection(exc: Exception) -> str:
    """User-facing reason a file was rejected (never exposes server paths)."""
    if isinstance(exc, Image.DecompressionBombError):
        return "Rejected: image dimensions are too large (possible decompression bomb)."
    if isinstance(exc, UnidentifiedImageError):
        return "Rejected: the file content is not a valid JPEG or PNG image."
    if isinstance(exc, ValueError):
        return f"Rejected: {exc}."
    return "Rejected: the image is corrupt or truncated and could not be read."


def unique_name(name: str, used: set) -> str:
    base, dot, ext = name.rpartition(".")
    candidate, n = name, 2
    while candidate in used:
        candidate = f"{base}_{n}.{ext}" if dot else f"{name}_{n}"
        n += 1
    used.add(candidate)
    return candidate


# ======================================================= job execution
def run_classification_job(job: dict, items: list[dict], tmp_dir: str, enqueued: float) -> None:
    clf: ImageClassifier = STATE["classifier"]
    try:
        update_job(job, status="running", started_at=now_iso(),
                   queue_wait_s=round(time.perf_counter() - enqueued, 4))

        def progress(done, total):
            with JOBS_LOCK:
                job["processed"] = done

        clf.reset_peak_memory()
        with ResourceMonitor(include_gpu=clf.is_cuda) as mon:
            t0 = time.perf_counter()
            out = classify_items(clf, items, job["batch_size"], progress)
            processing_s = time.perf_counter() - t0
        usage = mon.summary()

        # Thumbnails for the results page (re-encoded by Pillow; not timed)
        thumbs = job_dir(job["id"]) / "thumbs"
        thumbs.mkdir(parents=True, exist_ok=True)
        paths = {it["name"]: it["path"] for it in items}
        for i, r in enumerate(out["results"]):
            try:
                with Image.open(paths[r["name"]]) as im:
                    im = im.convert("RGB")
                    im.thumbnail((160, 160))
                    im.save(thumbs / f"{i}.jpg", "JPEG", quality=85)
                r["thumb"] = f"{i}.jpg"
            except OSError:
                r["thumb"] = None

        n_ok = len(out["results"])
        total_server_s = job["save_validate_s"] + processing_s
        metrics = {
            "submitted": job["submitted"],
            "successful": n_ok,
            "failed": len(out["failed"]) + len(job["failed"]),
            "batch_size": job["batch_size"],
            "model_load_s": clf.model_load_seconds,
            "save_validate_s": job["save_validate_s"],
            "preprocess_s": out["preprocess_seconds"],
            "inference_s": out["inference_seconds"],
            "processing_s": processing_s,
            "total_server_s": total_server_s,
            "avg_total_ms_per_image": total_server_s / n_ok * 1000 if n_ok else None,
            "avg_preprocess_ms_per_image": out["preprocess_seconds"] / n_ok * 1000 if n_ok else None,
            "avg_inference_ms_per_image": out["inference_seconds"] / n_ok * 1000 if n_ok else None,
            "images_per_sec_total": n_ok / total_server_s if n_ok and total_server_s else None,
            "images_per_sec_inference": n_ok / out["inference_seconds"] if n_ok and out["inference_seconds"] else None,
            **usage,
            "torch_peak_allocated_mb": clf.gpu_memory().get("torch_peak_allocated_mb"),
        }
        failed_all = job["failed"] + out["failed"]
        rows = prediction_rows(out["results"], failed_all, job["batch_size"],
                               STATE["device_info"]["execution_mode"],
                               load_expected_labels(config.DATASET_DIR))
        write_csv(job_dir(job["id"]) / "predictions.csv", PREDICTION_FIELDS, rows)
        update_job(job, status="done", finished_at=now_iso(), processed=job["total"],
                   results=out["results"], failed=failed_all, metrics=metrics)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)  # delete uploaded originals


def run_benchmark_job(job: dict, batch_sizes: list[int], repeats: int) -> None:
    clf: ImageClassifier = STATE["classifier"]
    update_job(job, status="running", started_at=now_iso())

    def progress(step, total, message):
        with JOBS_LOCK:
            job["processed"], job["total"], job["message"] = step, total, message

    log_lines: list[str] = []
    result = run_benchmark(clf, config.DATASET_DIR, batch_sizes, repeats,
                           config.WARMUP_ITERATIONS, BENCH_DIR, progress,
                           log=lambda s: (print(s, flush=True), log_lines.append(s)))
    medians = [r for r in result["rows"] if r["run"] == "median"]
    update_job(job, status="done", finished_at=now_iso(), benchmark_id=result["id"],
               medians=medians, processed=job["total"])


# ================================================================ helpers
def model_ready():
    if STATE["error"]:
        return jsonify(error=STATE["error"]), 503
    if STATE["classifier"] is None:
        return jsonify(error="The model is still loading. Try again in a few seconds."), 503
    return None


def list_benchmarks() -> list[dict]:
    runs = []
    for d in sorted(BENCH_DIR.iterdir(), reverse=True) if BENCH_DIR.exists() else []:
        f = d / "benchmark.json"
        if d.is_dir() and BENCH_ID_RE.match(d.name) and f.exists():
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            data["medians"] = [r for r in data["rows"] if r["run"] == "median"]
            runs.append(data)
    return runs


@app.context_processor
def inject_globals():
    return {"device_info": STATE["device_info"], "model_error": STATE["error"],
            "config": config, "model_name": MODEL_NAME}


@app.template_filter("num")
def fmt_num(value, digits=2):
    if value is None or value == "" or isinstance(value, Undefined):
        return "-"
    try:
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return value


# ================================================================= routes
@app.get("/")
def index():
    with JOBS_LOCK:
        recent = sorted(JOBS.values(), key=lambda j: j["created_at"], reverse=True)[:5]
    return render_template("index.html", recent=recent)


@app.post("/api/classify")
def api_classify():
    not_ready = model_ready()
    if not_ready:
        return not_ready
    files = [f for f in request.files.getlist("images") if f and f.filename]
    # The request body has been fully received at this point; server-side
    # processing time starts now (network upload time is excluded).
    t_start = time.perf_counter()
    if not files:
        return jsonify(error="No files were uploaded. Choose at least one image."), 400
    if len(files) > config.MAX_FILES_PER_REQUEST:
        return jsonify(error=f"Too many files: {len(files)}. The limit is "
                             f"{config.MAX_FILES_PER_REQUEST} images per request."), 400
    try:
        batch_size = int(request.form.get("batch_size", config.DEFAULT_BATCH_SIZE))
    except ValueError:
        batch_size = -1
    if batch_size not in config.SUPPORTED_BATCH_SIZES:
        return jsonify(error=f"Batch size must be one of {config.SUPPORTED_BATCH_SIZES}."), 400

    job_id = uuid.uuid4().hex
    tmp_dir = tempfile.mkdtemp(prefix="aiclf-upload-")
    items, failed, used = [], [], set()
    try:
        for i, storage in enumerate(files, start=1):
            display = unique_name(secure_filename(storage.filename) or f"upload_{i}", used)
            ext = allowed_extension(storage.filename)
            if not ext:
                failed.append({"name": display, "error": "Unsupported file format. "
                               f"Allowed formats: {', '.join(sorted(config.ALLOWED_EXTENSIONS))}."})
                continue
            dest = Path(tmp_dir) / f"{uuid.uuid4().hex}.{ext}"  # never trust the client filename
            try:
                save_upload(storage, dest)
                validate_image(dest)
            except Exception as exc:  # too large, not an image, corrupt, decompression bomb
                dest.unlink(missing_ok=True)
                failed.append({"name": display, "error": describe_rejection(exc)})
                continue
            items.append({"name": display, "path": str(dest)})
    except Exception:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise

    job = {
        "id": job_id, "type": "classify", "status": "queued", "created_at": now_iso(),
        "batch_size": batch_size, "submitted": len(files), "total": len(items),
        "processed": 0, "failed": failed,
        "save_validate_s": time.perf_counter() - t_start,
        "execution_mode": STATE["device_info"]["execution_mode"],
        "device_name": STATE["device_info"].get("gpu_name") or STATE["device_info"]["cpu_model"],
    }
    with JOBS_LOCK:
        JOBS[job_id] = job
        save_job(job)
    WORK_QUEUE.put(("classify", job, (items, tmp_dir, time.perf_counter())))
    return jsonify(job_id=job_id, url=url_for("job_page", job_id=job_id)), 202


@app.get("/api/jobs/<job_id>")
def api_job(job_id):
    if not ID_RE.match(job_id) or job_id not in JOBS:
        return jsonify(error="Unknown job"), 404
    job = JOBS[job_id]
    with JOBS_LOCK:
        return jsonify({k: job.get(k) for k in (
            "id", "type", "status", "processed", "total", "message", "error",
            "benchmark_id")} | {"queue_position": WORK_QUEUE.qsize()})


@app.get("/jobs/<job_id>")
def job_page(job_id):
    if not ID_RE.match(job_id) or job_id not in JOBS:
        abort(404)
    job = JOBS[job_id]
    if job["type"] == "benchmark":
        return render_template("benchmark_job.html", job=job,
                               runs=[r for r in list_benchmarks() if r["id"] == job.get("benchmark_id")])
    return render_template("job.html", job=job)


@app.get("/jobs/<job_id>/predictions.csv")
def job_csv(job_id):
    if not ID_RE.match(job_id) or not (job_dir(job_id) / "predictions.csv").exists():
        abort(404)
    return send_from_directory(job_dir(job_id), "predictions.csv", as_attachment=True,
                               download_name=f"predictions-{job_id[:8]}.csv")


@app.get("/jobs/<job_id>/thumbs/<name>")
def job_thumb(job_id, name):
    if not ID_RE.match(job_id) or not THUMB_RE.match(name):
        abort(404)
    return send_from_directory(job_dir(job_id) / "thumbs", name, mimetype="image/jpeg")


@app.get("/history")
def history():
    with JOBS_LOCK:
        jobs = sorted(JOBS.values(), key=lambda j: j["created_at"], reverse=True)
    return render_template("history.html", jobs=jobs)


@app.get("/benchmark")
def benchmark_page():
    try:
        n_images = len(list_dataset(config.DATASET_DIR))
        dataset_error = None
    except SystemExit as exc:
        n_images, dataset_error = 0, str(exc)
    return render_template("benchmark.html", runs=list_benchmarks(),
                           n_images=n_images, dataset_error=dataset_error)


@app.post("/api/benchmark")
def api_benchmark():
    not_ready = model_ready()
    if not_ready:
        return not_ready
    try:
        list_dataset(config.DATASET_DIR)
    except SystemExit as exc:
        return jsonify(error=str(exc)), 400
    data = request.get_json(silent=True) or {}
    try:
        batch_sizes = sorted({int(b) for b in data.get("batch_sizes", config.SUPPORTED_BATCH_SIZES)})
        repeats = int(data.get("repeats", config.BENCHMARK_REPEATS))
    except (TypeError, ValueError):
        return jsonify(error="Invalid benchmark settings."), 400
    if not batch_sizes or any(b not in config.SUPPORTED_BATCH_SIZES for b in batch_sizes):
        return jsonify(error=f"Batch sizes must be chosen from {config.SUPPORTED_BATCH_SIZES}."), 400
    if not 3 <= repeats <= 10:
        return jsonify(error="Repetitions must be between 3 and 10."), 400
    job_id = uuid.uuid4().hex
    job = {"id": job_id, "type": "benchmark", "status": "queued", "created_at": now_iso(),
           "batch_sizes": batch_sizes, "repeats": repeats, "processed": 0,
           "total": len(batch_sizes) * repeats, "message": "waiting to start",
           "execution_mode": STATE["device_info"]["execution_mode"],
           "device_name": STATE["device_info"].get("gpu_name") or STATE["device_info"]["cpu_model"]}
    with JOBS_LOCK:
        JOBS[job_id] = job
        save_job(job)
    WORK_QUEUE.put(("benchmark", job, (batch_sizes, repeats)))
    return jsonify(job_id=job_id, url=url_for("job_page", job_id=job_id)), 202


@app.get("/benchmarks/<run_id>/<filename>")
def benchmark_file(run_id, filename):
    if not BENCH_ID_RE.match(run_id) or filename not in BENCH_FILES:
        abort(404)
    return send_from_directory(BENCH_DIR / run_id, filename, as_attachment=True,
                               download_name=f"{run_id}-{filename}")


@app.get("/system")
def system_page():
    return render_template("system.html")


@app.get("/api/system")
def api_system():
    clf = STATE["classifier"]
    data = snapshot(include_gpu=bool(clf and clf.is_cuda))
    if clf:
        data["torch_gpu_memory"] = clf.gpu_memory()
    data["busy"] = WORK_QUEUE.unfinished_tasks > 0
    return jsonify(data)


@app.get("/health")
def health():
    if STATE["error"]:
        return jsonify(status="error", error=STATE["error"]), 503
    return jsonify(status="ok" if STATE["classifier"] else "loading",
                   device=config.DEVICE, model=MODEL_NAME)


# ========================================================== error pages
@app.errorhandler(RequestEntityTooLarge)
def too_large(_exc):
    msg = (f"Upload too large. The whole request must be under {config.MAX_REQUEST_SIZE_MB} MB "
           f"and each image under {config.MAX_FILE_SIZE_MB} MB.")
    if request.path.startswith("/api/"):
        return jsonify(error=msg), 413
    return render_template("error.html", code=413, message=msg), 413


@app.errorhandler(404)
def not_found(_exc):
    if request.path.startswith("/api/"):
        return jsonify(error="Not found"), 404
    return render_template("error.html", code=404, message="Page not found."), 404


@app.errorhandler(500)
def server_error(_exc):
    if request.path.startswith("/api/"):
        return jsonify(error="Internal server error - see the server log."), 500
    return render_template("error.html", code=500,
                           message="Internal server error - see the terminal running the app."), 500


# ============================================================== start-up
load_jobs_from_disk()
load_model()
threading.Thread(target=worker_loop, name="inference-worker", daemon=True).start()

if __name__ == "__main__":
    # Development server (used for local testing). run.sh uses gunicorn.
    app.run(host=config.HOST, port=config.PORT, threaded=True, debug=False)
