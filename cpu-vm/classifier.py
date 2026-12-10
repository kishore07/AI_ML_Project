"""
classifier.py - ResNet-50 image classifier shared by the CPU VM and GPU VM.

This file is byte-for-byte identical in cpu-vm/ and gpu-vm/. The only
difference between the two applications is DEVICE in config.py.

Fairness rules implemented here:
  * Same architecture (torchvision ResNet-50) and same pretrained weights
    (ResNet50_Weights.IMAGENET1K_V2). The SHA-256 of the weights file is
    reported so you can prove both VMs used identical weights.
  * Same preprocessing pipeline (resize 224, centre-crop 224, ImageNet
    normalisation), same FP32 precision, same eval()/inference_mode().
  * The requested device is used explicitly. If "cuda" is requested and CUDA
    is not available, a DeviceError is raised: there is NO silent CPU fallback.
  * GPU work is asynchronous, so torch.cuda.synchronize() is called before
    starting and before stopping every inference timer.
"""
from __future__ import annotations

import hashlib
import os
import platform
import threading
import time
from pathlib import Path

import torch
from PIL import Image
from torchvision import models, transforms

MODEL_NAME = "ResNet-50"
WEIGHTS = models.ResNet50_Weights.IMAGENET1K_V2
WEIGHTS_NAME = "torchvision ResNet50_Weights.IMAGENET1K_V2"
IMAGE_SIZE = 224
PRECISION = "float32 (FP32)"
TOP_K = 5

# Identical preprocessing on both VMs. Dataset images are already 224x224, so
# for them Resize/CenterCrop are no-ops; uploaded photos of other sizes are
# resized so the shorter side is 224 px and then centre-cropped.
PREPROCESS = transforms.Compose([
    transforms.Resize(IMAGE_SIZE, antialias=True),
    transforms.CenterCrop(IMAGE_SIZE),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
])
PREPROCESS_DESCRIPTION = (
    "RGB convert -> Resize(shorter side 224) -> CenterCrop(224x224) -> "
    "ToTensor -> Normalize(ImageNet mean/std)"
)


class DeviceError(RuntimeError):
    """Raised when the requested compute device cannot be used."""


def resolve_device(requested: str) -> torch.device:
    requested = (requested or "").strip().lower()
    if requested == "cpu":
        return torch.device("cpu")
    if requested == "cuda":
        if torch.version.cuda is None:
            raise DeviceError(
                "DEVICE is 'cuda' but the installed PyTorch build is CPU-only "
                f"(torch {torch.__version__}). Install the CUDA-enabled build: "
                "run ./install.sh in the gpu-vm folder (it uses the official "
                "PyTorch CUDA wheel index). The application will NOT fall back to CPU."
            )
        if not torch.cuda.is_available():
            raise DeviceError(
                "DEVICE is 'cuda' but torch.cuda.is_available() is False. "
                f"PyTorch {torch.__version__} was built for CUDA {torch.version.cuda}, "
                "but no usable NVIDIA GPU/driver was found. Check 'nvidia-smi' "
                "works, the NVIDIA driver is installed and the VM was rebooted. "
                "The application will NOT fall back to CPU."
            )
        return torch.device("cuda:0")
    raise DeviceError(f"Unsupported DEVICE value {requested!r}; use 'cpu' or 'cuda'.")


def _cpu_model_name() -> str:
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine() or "unknown CPU"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class ImageClassifier:
    """Loads ResNet-50 once on the requested device and classifies images."""

    def __init__(self, device_name: str):
        torch.manual_seed(0)
        self.requested_device = device_name
        self.device = resolve_device(device_name)
        self.lock = threading.Lock()

        # Download (first run only) is kept OUT of the model-load timer.
        t0 = time.perf_counter()
        weights_path = self._ensure_weights_downloaded()
        self.weights_download_seconds = time.perf_counter() - t0

        # ---- Model loading time: build network + load weights + move to device
        self._sync()
        t0 = time.perf_counter()
        model = models.resnet50(weights=None)
        state_dict = torch.load(weights_path, map_location="cpu", weights_only=True)
        model.load_state_dict(state_dict)
        model.eval()
        model.to(self.device)
        self._sync()
        self.model_load_seconds = time.perf_counter() - t0
        self.model = model

        # ---- Verify the model really lives on the requested device
        param_device = next(model.parameters()).device
        if param_device.type != self.device.type:
            raise DeviceError(
                f"Model parameters are on {param_device}, expected {self.device}."
            )
        self.parameter_device = str(param_device)

        self.categories = WEIGHTS.meta["categories"]
        self.weights_path = str(weights_path)
        self.weights_sha256 = _sha256(weights_path)
        self.parameter_count = sum(p.numel() for p in model.parameters())
        self.warmup_seconds = 0.0

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _ensure_weights_downloaded() -> Path:
        filename = os.path.basename(WEIGHTS.url)
        ckpt_dir = Path(torch.hub.get_dir()) / "checkpoints"
        path = ckpt_dir / filename
        if not path.exists():
            ckpt_dir.mkdir(parents=True, exist_ok=True)
            torch.hub.download_url_to_file(WEIGHTS.url, str(path), progress=True)
        return path

    @property
    def is_cuda(self) -> bool:
        return self.device.type == "cuda"

    def _sync(self) -> None:
        if self.device.type == "cuda":
            torch.cuda.synchronize(self.device)

    # ------------------------------------------------------------ preprocessing
    @staticmethod
    def preprocess(path: str | Path) -> torch.Tensor:
        """Open an image file and return a normalised 3x224x224 tensor."""
        with Image.open(path) as img:
            img = img.convert("RGB")
            return PREPROCESS(img)

    # ---------------------------------------------------------------- inference
    def predict_batch(self, tensors: list[torch.Tensor], top_k: int = TOP_K):
        """Classify a list of preprocessed tensors as ONE batch.

        Returns (predictions, inference_seconds). The timed region covers the
        host->device copy, the forward pass, softmax and top-k, and the copy of
        results back to the host, bracketed by CUDA synchronisation on the GPU.
        """
        batch = torch.stack(tensors)
        with self.lock, torch.inference_mode():
            self._sync()
            t0 = time.perf_counter()
            logits = self.model(batch.to(self.device))
            probs = torch.softmax(logits, dim=1)
            conf, idx = torch.topk(probs, k=top_k, dim=1)
            conf, idx = conf.cpu(), idx.cpu()
            self._sync()
            elapsed = time.perf_counter() - t0

        predictions = []
        for row_conf, row_idx in zip(conf.tolist(), idx.tolist()):
            predictions.append({
                "label": self.categories[row_idx[0]],
                "class_index": row_idx[0],
                "confidence": row_conf[0],
                "top5": [
                    {"label": self.categories[i], "class_index": i, "confidence": c}
                    for i, c in zip(row_idx, row_conf)
                ],
            })
        return predictions, elapsed

    def warmup(self, batch_sizes=(1, 8, 16, 32), iterations: int = 3) -> float:
        """Run untimed dummy batches so lazy initialisation (CUDA context,
        cuDNN kernel selection, memory allocation, CPU thread pools) does not
        distort the first real measurement."""
        t0 = time.perf_counter()
        with self.lock, torch.inference_mode():
            for bs in batch_sizes:
                dummy = torch.zeros(bs, 3, IMAGE_SIZE, IMAGE_SIZE)
                for _ in range(iterations):
                    self.model(dummy.to(self.device))
            self._sync()
        self.warmup_seconds = time.perf_counter() - t0
        return self.warmup_seconds

    # ------------------------------------------------------------- information
    def gpu_memory(self) -> dict:
        if not self.is_cuda:
            return {}
        return {
            "torch_allocated_mb": torch.cuda.memory_allocated(self.device) / 2**20,
            "torch_reserved_mb": torch.cuda.memory_reserved(self.device) / 2**20,
            "torch_peak_allocated_mb": torch.cuda.max_memory_allocated(self.device) / 2**20,
        }

    def reset_peak_memory(self) -> None:
        if self.is_cuda:
            torch.cuda.reset_peak_memory_stats(self.device)

    def device_info(self) -> dict:
        info = {
            "execution_mode": "GPU (CUDA)" if self.is_cuda else "CPU",
            "requested_device": self.requested_device,
            "torch_device": str(self.device),
            "parameter_device": self.parameter_device,
            "model_name": MODEL_NAME,
            "weights": WEIGHTS_NAME,
            "weights_file": os.path.basename(self.weights_path),
            "weights_sha256": self.weights_sha256,
            "parameter_count": self.parameter_count,
            "image_size": f"{IMAGE_SIZE}x{IMAGE_SIZE}",
            "precision": PRECISION,
            "preprocessing": PREPROCESS_DESCRIPTION,
            "model_load_seconds": self.model_load_seconds,
            "warmup_seconds": self.warmup_seconds,
            "torch_version": torch.__version__,
            "torch_cuda_build": torch.version.cuda or "none (CPU-only build)",
            "python_version": platform.python_version(),
            "os": platform.platform(),
            "hostname": platform.node(),
            "cpu_model": _cpu_model_name(),
            "cpu_logical_cores": os.cpu_count(),
            "torch_cpu_threads": torch.get_num_threads(),
        }
        if self.is_cuda:
            props = torch.cuda.get_device_properties(self.device)
            info.update({
                "gpu_name": torch.cuda.get_device_name(self.device),
                "gpu_total_memory_gb": round(props.total_memory / 2**30, 2),
                "gpu_compute_capability": f"{props.major}.{props.minor}",
                "cudnn_version": torch.backends.cudnn.version(),
            })
        return info
