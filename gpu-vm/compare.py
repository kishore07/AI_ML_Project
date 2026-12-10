#!/usr/bin/env python3
"""
compare.py - build the CPU-vs-GPU comparison chart and table from the two
benchmark-results.csv files produced by benchmark.py (or the /benchmark page).

Usage:
  python compare.py --cpu cpu-benchmark-results.csv --gpu gpu-benchmark-results.csv
  python compare.py --cpu cpu.csv --gpu gpu.csv --output comparison/

Outputs:
  CPU-vs-GPU-comparison.png   chart (throughput, time per image, speed-up)
  comparison.csv              side-by-side median values per batch size
  comparison-summary.txt      readable summary with fairness checks

Only measured values are used - nothing is estimated or invented.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CPU_COLOR, GPU_COLOR = "#2a6fdb", "#3d9a2b"


def read_medians(path: Path) -> dict[int, dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r.get("run") == "median"]
    if not rows:
        raise SystemExit(f"{path}: no 'median' rows found - is this a benchmark-results.csv?")
    return {int(r["batch_size"]): r for r in rows}


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cpu", required=True, type=Path, help="benchmark-results.csv from the CPU VM")
    ap.add_argument("--gpu", required=True, type=Path, help="benchmark-results.csv from the GPU VM")
    ap.add_argument("--output", type=Path, default=Path("comparison"))
    args = ap.parse_args(argv)

    cpu, gpu = read_medians(args.cpu), read_medians(args.gpu)
    batch_sizes = sorted(set(cpu) & set(gpu))
    if not batch_sizes:
        raise SystemExit("The two files have no batch size in common - run both with the same batch sizes.")
    args.output.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------- fairness checks
    any_c, any_g = cpu[batch_sizes[0]], gpu[batch_sizes[0]]
    if not any_c.get("execution_mode", "").startswith("CPU"):
        raise SystemExit(f"{args.cpu} was not produced on a CPU VM (execution_mode={any_c.get('execution_mode')}).")
    if not any_g.get("execution_mode", "").startswith("GPU"):
        raise SystemExit(f"{args.gpu} was not produced on a GPU VM (execution_mode={any_g.get('execution_mode')}).")
    checks = []
    for field, label in [("weights_sha256", "Model weights (SHA-256)"),
                         ("dataset_fingerprint", "Dataset fingerprint"),
                         ("images", "Number of images"),
                         ("precision", "Numeric precision"),
                         ("torch_version", "PyTorch version (base)")]:
        a, b = any_c.get(field, ""), any_g.get(field, "")
        if field == "torch_version":
            a, b = a.split("+")[0], b.split("+")[0]
        checks.append((label, "SAME" if a == b else "DIFFERENT", a, b))

    # --------------------------------------------------------- comparison table
    rows = []
    for bs in batch_sizes:
        c, g = cpu[bs], gpu[bs]
        c_ips, g_ips = fnum(c["images_per_sec_total"]), fnum(g["images_per_sec_total"])
        c_tot, g_tot = fnum(c["total_processing_s"]), fnum(g["total_processing_s"])
        c_inf, g_inf = fnum(c["inference_s"]), fnum(g["inference_s"])
        rows.append({
            "batch_size": bs,
            "cpu_total_s": c_tot, "gpu_total_s": g_tot,
            "cpu_inference_s": c_inf, "gpu_inference_s": g_inf,
            "cpu_preprocess_s": fnum(c["preprocess_s"]), "gpu_preprocess_s": fnum(g["preprocess_s"]),
            "cpu_ms_per_image": fnum(c["avg_total_ms_per_image"]), "gpu_ms_per_image": fnum(g["avg_total_ms_per_image"]),
            "cpu_images_per_s": c_ips, "gpu_images_per_s": g_ips,
            "speedup_total": round(c_tot / g_tot, 2) if c_tot and g_tot else None,
            "speedup_inference": round(c_inf / g_inf, 2) if c_inf and g_inf else None,
            "cpu_util_avg": fnum(c["cpu_util_avg_percent"]), "gpu_util_avg": fnum(g["gpu_util_avg_percent"]),
            "gpu_mem_peak_mb": fnum(g["gpu_mem_peak_mb"]),
        })
    with open(args.output / "comparison.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # ------------------------------------------------------------------ chart
    labels = [str(b) for b in batch_sizes]
    x = range(len(batch_sizes))
    width = 0.38
    fig, axes = plt.subplots(1, 3, figsize=(17, 5.6))
    fig.suptitle(f"ResNet-50 inference on {any_c['images']} images: CPU vs GPU (median of repetitions)",
                 fontsize=14, fontweight="bold")
    cpu_name = f"CPU - {any_c['device_name'][:38]}"
    gpu_name = f"GPU - {any_g['device_name'][:38]}"

    def bars(ax, key_c, key_g, title, ylabel, fmt):
        vc = [r[key_c] or 0 for r in rows]
        vg = [r[key_g] or 0 for r in rows]
        bc = ax.bar([i - width / 2 for i in x], vc, width, label=cpu_name, color=CPU_COLOR)
        bg = ax.bar([i + width / 2 for i in x], vg, width, label=gpu_name, color=GPU_COLOR)
        ax.bar_label(bc, fmt=fmt, fontsize=8, padding=2)
        ax.bar_label(bg, fmt=fmt, fontsize=8, padding=2)
        ax.set_xticks(list(x), labels)
        ax.set_xlabel("Batch size")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.grid(axis="y", alpha=.3)
        ax.margins(y=0.15)
        ax.spines[["top", "right"]].set_visible(False)

    bars(axes[0], "cpu_images_per_s", "gpu_images_per_s", "Throughput (higher is better)", "Images per second", "%.1f")
    bars(axes[1], "cpu_ms_per_image", "gpu_ms_per_image", "Time per image (lower is better)", "Milliseconds per image", "%.1f")
    sp_t = [r["speedup_total"] or 0 for r in rows]
    sp_i = [r["speedup_inference"] or 0 for r in rows]
    b1 = axes[2].bar([i - width / 2 for i in x], sp_t, width, label="End-to-end (incl. preprocessing)", color="#7a5cc4")
    b2 = axes[2].bar([i + width / 2 for i in x], sp_i, width, label="Inference only", color="#e08a1e")
    axes[2].bar_label(b1, fmt="%.1fx", fontsize=8, padding=2)
    axes[2].bar_label(b2, fmt="%.1fx", fontsize=8, padding=2)
    axes[2].axhline(1, color="#555", lw=1, ls="--")
    axes[2].set_xticks(list(x), labels)
    axes[2].set_xlabel("Batch size")
    axes[2].set_ylabel("GPU speed-up (CPU time / GPU time)")
    axes[2].set_title("GPU speed-up over CPU")
    axes[2].grid(axis="y", alpha=.3)
    axes[2].set_ylim(0, max(sp_t + sp_i + [1]) * 1.4)
    axes[2].spines[["top", "right"]].set_visible(False)
    axes[2].legend(fontsize=8, loc="upper left")
    handles, lbls = axes[0].get_legend_handles_labels()
    fig.legend(handles, lbls, loc="lower center", ncol=2, fontsize=9, frameon=False)
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    chart = args.output / "CPU-vs-GPU-comparison.png"
    fig.savefig(chart, dpi=150)
    plt.close(fig)

    # ---------------------------------------------------------------- summary
    lines = ["CPU vs GPU COMPARISON (median values, measured)", "=" * 72,
             f"CPU: {any_c['device_name']}  | PyTorch {any_c['torch_version']}",
             f"GPU: {any_g['device_name']}  | PyTorch {any_g['torch_version']} (CUDA {any_g['torch_cuda_build']})",
             "", "Fairness checks:"]
    for label, status, a, b in checks:
        lines.append(f"  [{status:9}] {label}" + ("" if status == "SAME" else f"  cpu={a[:20]} gpu={b[:20]}"))
    lines += ["", f"{'Batch':>5} {'CPU img/s':>10} {'GPU img/s':>10} {'CPU ms/img':>11} {'GPU ms/img':>11} {'Speed-up':>9} {'Infer speed-up':>15}"]
    for r in rows:
        lines.append(f"{r['batch_size']:>5} {r['cpu_images_per_s']:>10.2f} {r['gpu_images_per_s']:>10.2f} "
                     f"{r['cpu_ms_per_image']:>11.2f} {r['gpu_ms_per_image']:>11.2f} "
                     f"{(r['speedup_total'] or 0):>8.2f}x {(r['speedup_inference'] or 0):>14.2f}x")
    lines += ["", "Speed-up = CPU time / GPU time. 'Infer' compares model forward passes only;",
              "end-to-end also includes JPEG decoding and preprocessing, which run on the CPU on both VMs.",
              f"Chart: {chart}"]
    text = "\n".join(lines) + "\n"
    (args.output / "comparison-summary.txt").write_text(text, encoding="utf-8")
    print(text)
    if any(s != "SAME" for _, s, _, _ in checks[:4]):
        print("WARNING: the runs were not made under identical conditions - see the fairness checks above.",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
