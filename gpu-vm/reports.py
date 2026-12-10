"""
reports.py - CSV / text report helpers shared by the web app and benchmark.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

PREDICTION_FIELDS = [
    "filename", "status", "predicted_label", "imagenet_class_index",
    "confidence_percent", "top5", "expected_category", "expected_imagenet_label",
    "top1_matches_expected", "expected_in_top5", "preprocess_ms",
    "inference_ms", "batch_size", "device", "error",
]


def csv_safe(value):
    """Prevent spreadsheet formula injection from user-supplied filenames."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: csv_safe(row.get(k, "")) for k in fieldnames})


def load_expected_labels(dataset_dir: Path) -> dict:
    """Read dataset/dataset-readme.csv (if present) -> {filename: row}."""
    readme = Path(dataset_dir).parent / "dataset-readme.csv"
    if not readme.exists():
        return {}
    with open(readme, newline="", encoding="utf-8") as f:
        return {row["filename"]: row for row in csv.DictReader(f)}


def prediction_rows(results: list[dict], failed: list[dict], batch_size: int,
                    device: str, expected: dict | None = None) -> list[dict]:
    expected = expected or {}
    rows = []
    for r in results:
        exp = expected.get(r["name"], {})
        exp_idx = exp.get("imagenet_class_index")
        top5_idx = [t["class_index"] for t in r["top5"]]
        rows.append({
            "filename": r["name"],
            "status": "success",
            "predicted_label": r["label"],
            "imagenet_class_index": r["class_index"],
            "confidence_percent": f"{r['confidence'] * 100:.2f}",
            "top5": "; ".join(f"{t['label']} ({t['confidence'] * 100:.1f}%)" for t in r["top5"]),
            "expected_category": exp.get("expected_category", ""),
            "expected_imagenet_label": exp.get("imagenet_label", ""),
            "top1_matches_expected": "" if exp_idx is None else ("yes" if int(exp_idx) == r["class_index"] else "no"),
            "expected_in_top5": "" if exp_idx is None else ("yes" if int(exp_idx) in top5_idx else "no"),
            "preprocess_ms": f"{r['preprocess_ms']:.3f}",
            "inference_ms": f"{r['inference_ms']:.3f}",
            "batch_size": batch_size,
            "device": device,
            "error": "",
        })
    for f in failed:
        rows.append({"filename": f["name"], "status": "failed", "batch_size": batch_size,
                     "device": device, "error": f["error"]})
    return rows


def dataset_fingerprint(paths: list[Path]) -> str:
    """SHA-256 over (filename, file hash) of every image - identical datasets
    on the two VMs produce identical fingerprints."""
    h = hashlib.sha256()
    for p in sorted(paths, key=lambda x: x.name):
        h.update(p.name.encode())
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()
