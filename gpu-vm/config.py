"""
config.py - the ONLY file that differs between cpu-vm/ and gpu-vm/.

Everything else (app.py, classifier.py, pipeline.py, monitor.py,
benchmark.py, templates, static files) is identical in both folders, which
guarantees both VMs run the same application logic.
"""
import os
from pathlib import Path

# Compute device used by PyTorch. cpu-vm: "cpu"   gpu-vm: "cuda"
DEVICE = "cuda"

# Which dataset folder this VM benchmarks (the two folders contain identical images)
DATASET_FOLDER_NAME = "gpu-images"

BASE_DIR = Path(__file__).resolve().parent
# Default layout:  azure-ai-image-classification/dataset/<DATASET_FOLDER_NAME>
DATASET_DIR = Path(os.environ.get(
    "DATASET_DIR", BASE_DIR.parent / "dataset" / DATASET_FOLDER_NAME)).resolve()
RESULTS_DIR = Path(os.environ.get("RESULTS_DIR", BASE_DIR / "results")).resolve()

# ---- Inference settings (keep identical on both VMs for a fair comparison)
SUPPORTED_BATCH_SIZES = (1, 8, 16, 32)
DEFAULT_BATCH_SIZE = 16
BENCHMARK_REPEATS = 3          # at least 3; the median is reported
WARMUP_ITERATIONS = 3          # untimed warm-up batches per batch size

# ---- Upload limits (secure upload handling)
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
ALLOWED_PIL_FORMATS = {"JPEG", "PNG"}
MAX_FILES_PER_REQUEST = 100
MAX_FILE_SIZE_MB = 10
MAX_REQUEST_SIZE_MB = 120       # whole multipart request

# ---- Web server
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "5000"))
