#!/usr/bin/env python3
"""
benchmark.py - reproducible ResNet-50 inference benchmark over the 100-image
dataset. Identical on the CPU VM and GPU VM (device comes from config.py).

Procedure (for every batch size, default 1, 8, 16, 32):
  1. Warm-up: untimed dummy batches of that size (WARMUP_ITERATIONS).
  2. N timed repetitions (default 3, minimum 3) over all images, each
     measuring preprocessing time, inference time (CUDA-synchronised on GPU),
     total processing time, throughput and CPU/GPU utilisation.
  3. The MEDIAN of the repetitions is reported.

Outputs (in results/benchmarks/<timestamp>_<device>/):
  benchmark-results.csv   every repetition + one "median" row per batch size
  predictions.csv         per-image predictions (first repetition, first batch size)
  performance-summary.txt human-readable summary
  benchmark.json          everything, machine-readable

Usage (inside the virtual environment):
  python benchmark.py
  python benchmark.py --batch-sizes 1,8,16,32 --repeats 5
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import config
from monitor import ResourceMonitor
from pipeline import classify_items
from reports import (dataset_fingerprint, load_expected_labels,
                     prediction_rows, write_csv, PREDICTION_FIELDS)

RESULT_FIELDS = [
    "run", "execution_mode", "device_name", "batch_size", "images", "successful",
    "failed", "model_load_s", "preprocess_s", "inference_s", "total_processing_s",
    "avg_total_ms_per_image", "avg_preprocess_ms_per_image",
    "avg_inference_ms_per_image", "images_per_sec_total",
    "images_per_sec_inference", "cpu_util_avg_percent", "cpu_util_peak_percent",
    "gpu_util_avg_percent", "gpu_util_peak_percent", "gpu_mem_peak_mb",
    "torch_peak_allocated_mb", "torch_version", "torch_cuda_build",
    "cpu_model", "torch_cpu_threads", "weights_sha256", "dataset_fingerprint",
    "precision", "timestamp_utc",
]
NUMERIC_FIELDS = [
    "successful", "failed", "preprocess_s", "inference_s", "total_processing_s",
    "avg_total_ms_per_image", "avg_preprocess_ms_per_image",
    "avg_inference_ms_per_image", "images_per_sec_total",
    "images_per_sec_inference", "cpu_util_avg_percent", "cpu_util_peak_percent",
    "gpu_util_avg_percent", "gpu_util_peak_percent", "gpu_mem_peak_mb",
    "torch_peak_allocated_mb",
]
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}


def list_dataset(dataset_dir: Path) -> list[Path]:
    if not dataset_dir.is_dir():
        raise SystemExit(f"Dataset folder not found: {dataset_dir}\n"
                         "Upload the dataset folder or set DATASET_DIR.")
    files = sorted(p for p in dataset_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS)
    if not files:
        raise SystemExit(f"No .jpg/.png images found in {dataset_dir}")
    return files


def _round(v, nd=4):
    return round(v, nd) if isinstance(v, float) else v


def run_benchmark(classifier, dataset_dir: Path, batch_sizes, repeats: int,
                  warmup_iterations: int, out_root: Path,
                  progress_cb=None, log=print) -> dict:
    repeats = max(3, int(repeats))
    files = list_dataset(Path(dataset_dir))
    items = [{"name": p.name, "path": str(p)} for p in files]
    fingerprint = dataset_fingerprint(files)
    info = classifier.device_info()
    device_name = info.get("gpu_name") or info["cpu_model"]
    expected = load_expected_labels(Path(dataset_dir))

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    out_dir = Path(out_root) / f"{stamp}_{classifier.device.type}"
    out_dir.mkdir(parents=True, exist_ok=True)

    log(f"Benchmark: {info['model_name']} on {info['execution_mode']} ({device_name})")
    log(f"Dataset: {dataset_dir} ({len(files)} images, fingerprint {fingerprint[:16]}...)")
    log(f"Batch sizes: {list(batch_sizes)}  repetitions: {repeats}  warm-up iterations: {warmup_iterations}")

    rows, prediction_source = [], None
    total_steps = len(batch_sizes) * repeats
    step = 0
    for bs in batch_sizes:
        log(f"\n--- batch size {bs}: warm-up ({warmup_iterations} untimed batches)")
        classifier.warmup(batch_sizes=(bs,), iterations=warmup_iterations)
        reps = []
        for rep in range(1, repeats + 1):
            classifier.reset_peak_memory()
            with ResourceMonitor(include_gpu=classifier.is_cuda) as mon:
                t0 = time.perf_counter()
                out = classify_items(classifier, items, bs)
                total = time.perf_counter() - t0
            usage = mon.summary()
            n_ok = len(out["results"])
            row = {
                "run": f"rep{rep}",
                "execution_mode": info["execution_mode"],
                "device_name": device_name,
                "batch_size": bs,
                "images": len(items),
                "successful": n_ok,
                "failed": len(out["failed"]),
                "model_load_s": _round(classifier.model_load_seconds),
                "preprocess_s": _round(out["preprocess_seconds"]),
                "inference_s": _round(out["inference_seconds"]),
                "total_processing_s": _round(total),
                "avg_total_ms_per_image": _round(total / max(n_ok, 1) * 1000, 3),
                "avg_preprocess_ms_per_image": _round(out["preprocess_seconds"] / max(n_ok, 1) * 1000, 3),
                "avg_inference_ms_per_image": _round(out["inference_seconds"] / max(n_ok, 1) * 1000, 3),
                "images_per_sec_total": _round(n_ok / total, 2) if total else 0,
                "images_per_sec_inference": _round(n_ok / out["inference_seconds"], 2) if out["inference_seconds"] else 0,
                **usage,
                "torch_peak_allocated_mb": _round(classifier.gpu_memory().get("torch_peak_allocated_mb"), 1),
                "torch_version": info["torch_version"],
                "torch_cuda_build": info["torch_cuda_build"],
                "cpu_model": info["cpu_model"],
                "torch_cpu_threads": info["torch_cpu_threads"],
                "weights_sha256": info["weights_sha256"],
                "dataset_fingerprint": fingerprint,
                "precision": info["precision"],
                "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            reps.append(row)
            rows.append(row)
            if prediction_source is None:
                prediction_source = (out, bs)
            step += 1
            log(f"  rep {rep}: total {total:.3f}s | inference {out['inference_seconds']:.3f}s | "
                f"{row['images_per_sec_total']} img/s | CPU avg {usage['cpu_util_avg_percent']}%"
                + (f" | GPU avg {usage['gpu_util_avg_percent']}%" if classifier.is_cuda else ""))
            if progress_cb:
                progress_cb(step, total_steps, f"batch size {bs}, repetition {rep}/{repeats}")

        median = dict(reps[0])
        median["run"] = "median"
        median["timestamp_utc"] = reps[-1]["timestamp_utc"]
        for field in NUMERIC_FIELDS:
            vals = [r[field] for r in reps if isinstance(r[field], (int, float))]
            median[field] = _round(float(statistics.median(vals)), 4) if vals else None
        rows.append(median)
        log(f"  MEDIAN: total {median['total_processing_s']}s | "
            f"{median['avg_total_ms_per_image']} ms/image | {median['images_per_sec_total']} img/s")

    # ---------------------------------------------------------------- outputs
    write_csv(out_dir / "benchmark-results.csv", RESULT_FIELDS, rows)

    out, pbs = prediction_source
    pred_rows = prediction_rows(out["results"], out["failed"], pbs,
                                info["execution_mode"], expected)
    write_csv(out_dir / "predictions.csv", PREDICTION_FIELDS, pred_rows)

    medians = [r for r in rows if r["run"] == "median"]
    summary_text = build_summary(info, device_name, dataset_dir, len(files), fingerprint,
                                 batch_sizes, repeats, warmup_iterations, medians, pred_rows)
    (out_dir / "performance-summary.txt").write_text(summary_text, encoding="utf-8")

    result = {"id": out_dir.name, "output_dir": str(out_dir), "device_info": info,
              "dataset_dir": str(dataset_dir), "dataset_fingerprint": fingerprint,
              "batch_sizes": list(batch_sizes), "repeats": repeats,
              "warmup_iterations": warmup_iterations, "rows": rows}
    (out_dir / "benchmark.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    log("\n" + summary_text)
    log(f"Results written to {out_dir}")
    return result


def build_summary(info, device_name, dataset_dir, n_images, fingerprint, batch_sizes,
                  repeats, warmup, medians, pred_rows) -> str:
    lines = []
    add = lines.append
    add("=" * 78)
    add("  AZURE AI IMAGE CLASSIFICATION - PERFORMANCE SUMMARY")
    add("=" * 78)
    add(f"Generated (UTC)      : {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    add(f"Host                 : {info['hostname']}")
    add(f"Execution mode       : {info['execution_mode']}")
    add(f"Device               : {device_name}")
    if info.get("gpu_name"):
        add(f"GPU memory           : {info['gpu_total_memory_gb']} GB  (compute capability {info['gpu_compute_capability']})")
    add(f"CPU                  : {info['cpu_model']}  ({info['cpu_logical_cores']} logical cores, torch threads {info['torch_cpu_threads']})")
    add(f"PyTorch              : {info['torch_version']}  (CUDA build: {info['torch_cuda_build']})")
    add(f"Model                : {info['model_name']}  - {info['weights']}")
    add(f"Weights SHA-256      : {info['weights_sha256']}")
    add(f"Precision            : {info['precision']}")
    add(f"Preprocessing        : {info['preprocessing']}")
    add(f"Model load time      : {info['model_load_seconds']:.3f} s (excludes one-time download)")
    add(f"Dataset              : {dataset_dir}  ({n_images} images)")
    add(f"Dataset fingerprint  : {fingerprint}")
    add(f"Batch sizes          : {', '.join(str(b) for b in batch_sizes)}")
    add(f"Repetitions          : {repeats} timed (median reported) after {warmup} warm-up batches")
    add("")
    add("MEDIAN RESULTS")
    add("-" * 78)
    hdr = f"{'Batch':>5} {'Total s':>9} {'Preproc s':>10} {'Infer s':>9} {'ms/img':>8} {'img/s':>8} {'Infer img/s':>12} {'CPU%':>6} {'GPU%':>6} {'GPU MB':>7}"
    add(hdr)
    for m in medians:
        def fmt(v, spec):
            if isinstance(v, (int, float)):
                return format(v, spec)
            return "-".rjust(int(spec.split(".")[0]))
        add(f"{m['batch_size']:>5} {fmt(m['total_processing_s'], '9.3f')} {fmt(m['preprocess_s'], '10.3f')} "
            f"{fmt(m['inference_s'], '9.3f')} {fmt(m['avg_total_ms_per_image'], '8.2f')} "
            f"{fmt(m['images_per_sec_total'], '8.2f')} {fmt(m['images_per_sec_inference'], '12.2f')} "
            f"{fmt(m['cpu_util_avg_percent'], '6.1f')} {fmt(m['gpu_util_avg_percent'], '6.1f')} "
            f"{fmt(m['gpu_mem_peak_mb'], '7.0f')}")
    add("")
    ok = [r for r in pred_rows if r["status"] == "success"]
    add(f"Successful classifications: {len(ok)} / {len(pred_rows)}")
    judged = [r for r in ok if r["top1_matches_expected"] in ("yes", "no")]
    if judged:
        top1 = sum(r["top1_matches_expected"] == "yes" for r in judged)
        top5 = sum(r["expected_in_top5"] == "yes" for r in judged)
        add(f"Top-1 matches expected ImageNet label: {top1}/{len(judged)}   "
            f"Expected label in top-5: {top5}/{len(judged)}")
    add("")
    add("NOTES")
    add("- All numbers above were measured on this machine during this run.")
    add("- 'Total' = preprocessing + inference + Python overhead for all images.")
    add("- 'Infer' includes host->device copy and is CUDA-synchronised on GPU.")
    add("- Predictions and confidence scores are the model's best guess; they are")
    add("  NOT guaranteed to be correct. A high confidence score can still be wrong.")
    add("=" * 78)
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="ResNet-50 CPU/GPU inference benchmark")
    parser.add_argument("--dataset", default=str(config.DATASET_DIR), help="folder of images")
    parser.add_argument("--batch-sizes", default=",".join(map(str, config.SUPPORTED_BATCH_SIZES)))
    parser.add_argument("--repeats", type=int, default=config.BENCHMARK_REPEATS,
                        help="timed repetitions per batch size (minimum 3)")
    parser.add_argument("--warmup", type=int, default=config.WARMUP_ITERATIONS)
    parser.add_argument("--output", default=str(config.RESULTS_DIR / "benchmarks"))
    args = parser.parse_args(argv)

    batch_sizes = [int(x) for x in args.batch_sizes.split(",") if x.strip()]
    bad = [b for b in batch_sizes if b not in config.SUPPORTED_BATCH_SIZES]
    if bad:
        parser.error(f"unsupported batch size(s) {bad}; use {config.SUPPORTED_BATCH_SIZES}")
    if args.repeats < 3:
        parser.error("--repeats must be at least 3")

    from classifier import DeviceError, ImageClassifier
    print(f"Loading ResNet-50 on device '{config.DEVICE}' ...")
    try:
        clf = ImageClassifier(config.DEVICE)
    except DeviceError as exc:
        print(f"\nERROR: {exc}\n", file=sys.stderr)
        return 2
    print(f"Model loaded in {clf.model_load_seconds:.3f} s on {clf.parameter_device}")
    run_benchmark(clf, Path(args.dataset), batch_sizes, args.repeats, args.warmup,
                  Path(args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
