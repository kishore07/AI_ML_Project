"""
pipeline.py - the batch classification loop used by BOTH the web
application and the command-line benchmark, so both measure exactly the
same work.

For every batch:
  1. Preprocess each image (decode + resize + normalise) - timed per image.
     Images that cannot be decoded are reported as failed, not silently dropped.
  2. Run one forward pass for the whole batch - timed with CUDA sync on GPU.
     Per-image inference time = batch inference time / images in the batch.
"""
from __future__ import annotations

import time
from typing import Callable, Iterable

from PIL import Image, UnidentifiedImageError


def chunked(items: list, size: int) -> Iterable[list]:
    for i in range(0, len(items), size):
        yield items[i:i + size]


def classify_items(classifier, items: list[dict], batch_size: int,
                   progress_cb: Callable[[int, int], None] | None = None) -> dict:
    """Classify items in batches.

    items: list of {"name": display name, "path": file path, ...extra keys kept}
    Returns {"results": [...], "failed": [...], "preprocess_seconds": float,
             "inference_seconds": float}
    """
    results, failed = [], []
    total_pre = total_inf = 0.0
    done = 0
    total = len(items)

    for batch in chunked(items, batch_size):
        tensors, ok_items, pre_times = [], [], []
        for item in batch:
            t0 = time.perf_counter()
            try:
                tensor = classifier.preprocess(item["path"])
            except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
                failed.append({**_public(item), "error": f"Could not read image ({exc.__class__.__name__})"})
                done += 1
                continue
            dt = time.perf_counter() - t0
            total_pre += dt
            tensors.append(tensor)
            ok_items.append(item)
            pre_times.append(dt)

        if tensors:
            try:
                preds, inf_seconds = classifier.predict_batch(tensors)
            except RuntimeError as exc:  # e.g. CUDA out of memory
                for item in ok_items:
                    failed.append({**_public(item), "error": f"Inference failed: {exc}"})
                done += len(ok_items)
                if progress_cb:
                    progress_cb(done, total)
                continue
            total_inf += inf_seconds
            per_image_inf = inf_seconds / len(tensors)
            for item, pred, pre in zip(ok_items, preds, pre_times):
                results.append({
                    **_public(item),
                    "label": pred["label"],
                    "class_index": pred["class_index"],
                    "confidence": pred["confidence"],
                    "top5": pred["top5"],
                    "preprocess_ms": pre * 1000,
                    "inference_ms": per_image_inf * 1000,
                    "batch_inference_ms": inf_seconds * 1000,
                    "batch_images": len(tensors),
                })
            done += len(ok_items)
        if progress_cb:
            progress_cb(done, total)

    return {"results": results, "failed": failed,
            "preprocess_seconds": total_pre, "inference_seconds": total_inf}


def _public(item: dict) -> dict:
    """Copy an item without its internal file path."""
    return {k: v for k, v in item.items() if k != "path"}
