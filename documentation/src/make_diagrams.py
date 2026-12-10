#!/usr/bin/env python3
"""
make_diagrams.py - draws Architecture.png and the teaching diagrams used in
the Word documents. Requires matplotlib.

  python documentation/src/make_diagrams.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
IMG = HERE / "img"
DOCS = HERE.parent
IMG.mkdir(exist_ok=True)

AZURE = "#0078d4"
NAVY = "#1b2a41"
CPU = "#2a6fdb"
GPU = "#3d9a2b"
GREY = "#6b7785"
FONT = "DejaVu Sans"
plt.rcParams["font.family"] = FONT


def box(ax, x, y, w, h, text="", fc="#ffffff", ec=NAVY, lw=1.4, fs=10, color=NAVY,
        bold=False, radius=0.02, ls="-", va="center", ha="center", tx=None, ty=None, alpha=1, z=2):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
                       fc=fc, ec=ec, lw=lw, ls=ls, alpha=alpha, zorder=z)
    ax.add_patch(p)
    if text:
        ax.text(tx if tx is not None else x + w / 2, ty if ty is not None else y + h / 2, text,
                ha=ha, va=va, fontsize=fs, color=color, fontweight="bold" if bold else "normal",
                zorder=z + 1, linespacing=1.3)
    return p


def arrow(ax, x1, y1, x2, y2, color=NAVY, lw=1.6, style="-|>", ls="-", text=None, fs=8.5,
          toff=(0, 0), z=5, rad=0.0):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=14, color=color,
                        lw=lw, ls=ls, zorder=z, connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(a)
    if text:
        ax.text((x1 + x2) / 2 + toff[0], (y1 + y2) / 2 + toff[1], text, fontsize=fs, color=color,
                ha="center", va="center", zorder=z + 1,
                bbox=dict(fc="white", ec="none", pad=1.5))


def canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


# =========================================================== Architecture
def architecture():
    W, H = 16, 12.4
    fig, ax = canvas(W, H)
    ax.text(W / 2, H - 0.35, "Azure AI Image Classification - CPU vs GPU Lab Architecture",
            ha="center", va="center", fontsize=17, fontweight="bold", color=NAVY)

    # Users on the left
    box(ax, 0.25, 7.6, 2.55, 2.1, "", fc="#f4f6f9", ec=GREY)
    ax.text(1.52, 9.35, "Instructor laptop", ha="center", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.text(1.52, 8.75, "Browser + SSH client\npublic IP x.x.x.x/32", ha="center", va="center", fontsize=8.8, color=GREY)
    ax.text(1.52, 7.95, "Projector -> students", ha="center", fontsize=8.6, color=GREY, style="italic")
    box(ax, 0.25, 4.4, 2.55, 1.8, "", fc="#f4f6f9", ec=GREY, ls="--")
    ax.text(1.52, 5.75, "Internet", ha="center", fontsize=10.5, fontweight="bold", color=NAVY)
    ax.text(1.52, 5.0, "PyPI, PyTorch wheels,\nUbuntu & NVIDIA repos,\nmodel weights", ha="center",
            va="center", fontsize=8.4, color=GREY)

    # Subscription / RG / VNet
    box(ax, 3.3, 0.35, 12.45, 11.25, "", fc="#f3f8fd", ec=AZURE, lw=2)
    ax.text(3.5, 11.33, "Azure Subscription", fontsize=12, fontweight="bold", color=AZURE, va="center")
    box(ax, 3.6, 0.6, 11.9, 10.4, "", fc="#ffffff", ec=AZURE, lw=1.5, ls="--")
    ax.text(3.8, 10.73, "Resource Group: rg-ai-cpu-gpu-lab   (delete this one group to remove everything)",
            fontsize=10.5, fontweight="bold", color=AZURE, va="center")
    box(ax, 3.9, 2.45, 11.3, 8.0, "", fc="#eef5ec", ec="#5b8a3c", lw=1.6)
    ax.text(4.1, 10.17, "Virtual Network: vnet-ai-lab   10.50.0.0/16", fontsize=10.5,
            fontweight="bold", color="#3c6b25", va="center")

    def column(x0, color, title, subnet, nsg, vm, size, spec, torch_txt, images):
        box(ax, x0, 2.7, 5.25, 7.15, "", fc="#ffffff", ec=color, lw=1.6)
        ax.text(x0 + 0.15, 9.6, subnet, fontsize=10, fontweight="bold", color=color, va="center")
        box(ax, x0 + 3.0, 9.38, 2.1, 0.42, nsg, fc="#fff4e5", ec="#d98c00", fs=8.2, color="#8a5a00")
        # public IP
        box(ax, x0 + 0.15, 8.72, 1.75, 0.5, "Public IP", fc="#fffbe6", ec="#c9a400", fs=8.6, color="#6f5c00")
        box(ax, x0 + 2.05, 8.72, 3.05, 0.5, "NIC  (private IP 10.50.x.4)", fc="#f4f6f9", ec=GREY, fs=8.3, color=NAVY)
        # VM box
        box(ax, x0 + 0.15, 2.9, 4.95, 5.5, "", fc="#f8fafc", ec=color, lw=2)
        ax.text(x0 + 2.62, 8.1, f"{title}: {vm}", ha="center", fontsize=10.5, fontweight="bold", color=color)
        ax.text(x0 + 2.62, 7.72, f"{size}  ·  {spec}", ha="center", fontsize=8.4, color=GREY)
        stack = [("Flask web app  :5000  (gunicorn)", "#ffffff"),
                 (torch_txt, "#ffffff"),
                 ("ResNet-50  ·  IMAGENET1K_V2 weights  ·  FP32", "#ffffff"),
                 (images, "#ffffff"),
                 ("predictions.csv · benchmark-results.csv", "#ffffff")]
        y = 6.85
        for i, (t, fc) in enumerate(stack):
            box(ax, x0 + 0.45, y, 4.35, 0.62, t, fc=fc, ec=color, fs=8.8, color=NAVY, z=4)
            if i < len(stack) - 1:
                arrow(ax, x0 + 2.62, y, x0 + 2.62, y - 0.28, color=color, lw=1.3)
            y -= 0.9
        return x0

    column(4.15, CPU, "CPU VM", "Subnet snet-cpu  10.50.1.0/24", "NSG nsg-cpu", "vm-ai-cpu",
           "Standard_D8as_v5", "8 vCPU · 32 GB RAM", "PyTorch (CPU build)  device = cpu",
           "dataset/cpu-images  (100 images)")
    column(9.7, GPU, "GPU VM", "Subnet snet-gpu  10.50.2.0/24", "NSG nsg-gpu", "vm-ai-gpu",
           "Standard_NC4as_T4_v3", "4 vCPU · 28 GB · NVIDIA T4 16 GB", "PyTorch (CUDA build)  device = cuda",
           "dataset/gpu-images  (same 100 images)")

    # Performance comparison
    box(ax, 6.5, 0.85, 6.4, 1.25, "Performance Comparison\ncompare.py -> CPU-vs-GPU-comparison.png + comparison.csv",
        fc="#f2ecfb", ec="#6b4fb3", fs=10, color="#3f2a80", bold=False, lw=1.8)
    arrow(ax, 6.77, 2.9, 8.6, 2.1, color=CPU, lw=1.6)
    arrow(ax, 12.32, 2.9, 10.8, 2.1, color=GPU, lw=1.6)

    # VNet internal traffic
    arrow(ax, 9.4, 5.2, 9.85, 5.2, color="#3c6b25", style="<|-|>", lw=1.4)
    ax.text(9.62, 5.55, "private\nVNet\ntraffic", ha="center", fontsize=7.5, color="#3c6b25", va="bottom")

    # Access arrows
    arrow(ax, 2.8, 9.2, 4.3, 8.97, color="#b54708", text="SSH :22\n(+ optional :5000)", fs=8, toff=(0.0, 0.45))
    ax.plot([2.8, 9.55], [8.55, 8.55], color="#b54708", lw=1.6, zorder=5)
    arrow(ax, 9.55, 8.55, 9.85, 8.85, color="#b54708")
    ax.text(1.52, 7.25, "NSG inbound rules:\nallow TCP 22 (and 5000\nif used) ONLY from the\ninstructor IP/32.\nAll other inbound denied.",
            fontsize=8.0, color="#b54708", ha="center", va="top",
            bbox=dict(fc="#fff8f0", ec="#e6b98a", boxstyle="round,pad=0.3"))
    arrow(ax, 4.3, 3.3, 2.8, 5.0, color=GREY, ls="--", text="outbound HTTPS\n(pip, apt, weights)", fs=7.8, toff=(0.1, -0.1))

    # Legend
    ax.text(0.3, 3.4, "Recommended access:\nSSH tunnel\nssh -L 5000:localhost:5000\n -> http://localhost:5000\n(no web port opened)",
            fontsize=8.3, color=NAVY, va="top",
            bbox=dict(fc="#eef4ff", ec=AZURE, boxstyle="round,pad=0.4"))
    fig.savefig(DOCS / "Architecture.png", dpi=170)
    fig.savefig(IMG / "architecture.png", dpi=130)
    plt.close(fig)


# ================================================================ teaching
def ai_hierarchy():
    fig, ax = canvas(9, 7.4)
    cx, cy = 4.0, 3.55
    rings = [(3.45, "#dbe9fb", "Artificial Intelligence", "machines doing tasks that need 'intelligence'"),
             (2.55, "#cde8d5", "Machine Learning", "learns patterns from data"),
             (1.65, "#fde9c8", "Deep Learning", "multi-layer neural networks"),
             (0.8, "#f6d3d3", "Generative AI", "creates new content")]
    for r, c, t, sub in rings:
        ax.add_patch(Circle((cx, cy), r, fc=c, ec=NAVY, lw=1.2))
        top = cy + r
        ty = cy + 0.15 if r < 1 else top - 0.35
        ax.text(cx, ty, t, ha="center", fontsize=11.5, fontweight="bold", color=NAVY)
        ax.text(cx, ty - 0.3, sub, ha="center", fontsize=8.3, color=GREY)
    ax.text(7.6, 0.55, "This lab: Computer Vision\n(ResNet-50 = Deep Learning,\nnot Generative AI)",
            fontsize=8.8, color=NAVY, ha="center",
            bbox=dict(fc="#fff", ec=GREY, boxstyle="round,pad=0.4"))
    fig.savefig(IMG / "ai-hierarchy.png", dpi=150)
    plt.close(fig)


def cpu_vs_gpu():
    fig, ax = canvas(11, 5)
    box(ax, 0.3, 0.4, 4.8, 4.0, "", fc="#eef4ff", ec=CPU, lw=2)
    ax.text(2.7, 4.05, "CPU - few powerful cores", ha="center", fontsize=12, fontweight="bold", color=CPU)
    for i in range(2):
        for j in range(4):
            box(ax, 0.6 + j * 1.1, 2.1 - i * 1.3, 0.95, 1.05, "core", fc=CPU, ec=CPU, fs=8.5, color="white")
    ax.text(2.7, 0.6, "8 vCPUs: complex logic, one task at a time per core", ha="center", fontsize=8.6, color=NAVY)
    box(ax, 5.9, 0.4, 4.8, 4.0, "", fc="#eef8ec", ec=GPU, lw=2)
    ax.text(8.3, 4.05, "GPU - thousands of simple cores", ha="center", fontsize=12, fontweight="bold", color=GPU)
    for i in range(14):
        for j in range(30):
            ax.add_patch(plt.Rectangle((6.1 + j * 0.147, 1.0 + i * 0.18), 0.12, 0.14, fc=GPU, ec="none", zorder=3))
    ax.text(8.3, 0.6, "NVIDIA T4: 2,560 CUDA cores + 320 Tensor Cores", ha="center", fontsize=8.6, color=NAVY)
    fig.savefig(IMG / "cpu-vs-gpu.png", dpi=150)
    plt.close(fig)


def neural_network():
    fig, ax = canvas(9, 4.6)
    layers = [3, 5, 5, 2]
    names = ["Input\n(pixels)", "Hidden layer 1", "Hidden layer 2", "Output\n(classes)"]
    xs = [1.2, 3.4, 5.6, 7.8]
    pos = []
    for x, n in zip(xs, layers):
        ys = [2.3 + (k - (n - 1) / 2) * 0.72 for k in range(n)]
        pos.append([(x, y) for y in ys])
    for a, b in zip(pos[:-1], pos[1:]):
        for (x1, y1) in a:
            for (x2, y2) in b:
                ax.plot([x1, x2], [y1, y2], color="#9fb3c8", lw=0.7, zorder=1)
    for li, layer in enumerate(pos):
        for (x, y) in layer:
            ax.add_patch(Circle((x, y), 0.22, fc=[CPU, "#7a5cc4", "#7a5cc4", GPU][li], ec="white", lw=1.5, zorder=3))
        ax.text(xs[li], 0.25, names[li], ha="center", fontsize=9, color=NAVY)
    ax.text(4.5, 4.35, "Each line is a weight (a number learned during training)", ha="center", fontsize=9.5, color=NAVY)
    fig.savefig(IMG / "neural-network.png", dpi=150)
    plt.close(fig)


def inference_pipeline():
    fig, ax = canvas(13, 3.4)
    steps = [("Image file\nimage004.jpg", "#f4f6f9"), ("Preprocess\nresize 224 x 224\nnormalise", "#eef4ff"),
             ("Tensor\n3 x 224 x 224\nnumbers", "#eef4ff"), ("ResNet-50\n50 layers\n25.6 M weights", "#fde9c8"),
             ("Softmax\n1,000\nprobabilities", "#eef8ec"), ("Prediction\n'boxer' 45%", "#eef8ec")]
    x = 0.3
    for i, (t, c) in enumerate(steps):
        box(ax, x, 0.8, 1.85, 1.9, t, fc=c, ec=NAVY, fs=9.5, color=NAVY)
        if i < len(steps) - 1:
            arrow(ax, x + 1.85, 1.75, x + 2.2, 1.75)
        x += 2.2
    ax.text(6.5, 3.1, "How the lab classifies one image (inference)", ha="center", fontsize=12, fontweight="bold", color=NAVY)
    ax.text(6.5, 0.35, "Preprocessing runs on the CPU on both VMs · the ResNet-50 step runs on the CPU (CPU VM) or GPU (GPU VM)",
            ha="center", fontsize=8.8, color=GREY)
    fig.savefig(IMG / "inference-pipeline.png", dpi=150)
    plt.close(fig)


def training_vs_inference():
    fig, ax = canvas(11, 4.4)
    box(ax, 0.3, 0.3, 5.0, 3.6, "", fc="#fff6ea", ec="#d98c00", lw=1.8)
    ax.text(2.8, 3.55, "TRAINING (done once, by researchers)", ha="center", fontsize=11, fontweight="bold", color="#8a5a00")
    ax.text(2.8, 1.9, "1.28 million labelled images\n-> forward pass -> compare with label\n-> calculate error (loss)\n"
            "-> backward pass: adjust weights\nrepeat for many epochs\n(days on many GPUs)",
            ha="center", va="center", fontsize=9.3, color=NAVY)
    box(ax, 5.7, 0.3, 5.0, 3.6, "", fc="#eef8ec", ec=GPU, lw=1.8)
    ax.text(8.2, 3.55, "INFERENCE (this lab)", ha="center", fontsize=11, fontweight="bold", color=GPU)
    ax.text(8.2, 1.9, "New image -> forward pass only\n-> prediction + confidence\nweights are fixed (not changed)\n"
            "milliseconds per image\nthe same pretrained weights\nare downloaded to both VMs",
            ha="center", va="center", fontsize=9.3, color=NAVY)
    arrow(ax, 5.3, 2.1, 5.7, 2.1)
    fig.savefig(IMG / "training-vs-inference.png", dpi=150)
    plt.close(fig)


def matrix_parallel():
    fig, ax = canvas(11, 4.2)
    ax.text(5.5, 3.9, "Why GPUs are fast at matrix maths", ha="center", fontsize=12, fontweight="bold", color=NAVY)
    # CPU sequential
    box(ax, 0.3, 0.3, 5.0, 3.2, "", fc="#eef4ff", ec=CPU)
    ax.text(2.8, 3.15, "CPU: a few results at a time", ha="center", fontsize=10, fontweight="bold", color=CPU)
    for i in range(6):
        for j in range(6):
            fc = CPU if (i == 0 and j < 3) else "#ffffff"
            ax.add_patch(plt.Rectangle((1.3 + j * 0.45, 0.6 + (5 - i) * 0.4), 0.4, 0.35, fc=fc, ec=CPU, lw=0.8, zorder=3))
    ax.text(2.8, 0.42, "cells filled one after another", ha="center", fontsize=8.5, color=GREY)
    box(ax, 5.7, 0.3, 5.0, 3.2, "", fc="#eef8ec", ec=GPU)
    ax.text(8.2, 3.15, "GPU: all results at the same time", ha="center", fontsize=10, fontweight="bold", color=GPU)
    for i in range(6):
        for j in range(6):
            ax.add_patch(plt.Rectangle((6.7 + j * 0.45, 0.6 + (5 - i) * 0.4), 0.4, 0.35, fc=GPU, ec=GPU, lw=0.8, zorder=3))
    ax.text(8.2, 0.42, "every output cell is an independent calculation", ha="center", fontsize=8.5, color=GREY)
    fig.savefig(IMG / "matrix-parallel.png", dpi=150)
    plt.close(fig)


def access_flow():
    fig, ax = canvas(12, 4.6)
    ax.text(6, 4.3, "How the instructor and students reach the two applications", ha="center",
            fontsize=12, fontweight="bold", color=NAVY)
    box(ax, 0.2, 1.4, 2.6, 2.0, "Instructor laptop\n\nbrowser tabs:\nlocalhost:5000 (CPU)\nlocalhost:5001 (GPU)",
        fc="#f4f6f9", ec=GREY, fs=9, color=NAVY)
    box(ax, 4.4, 2.55, 3.2, 1.0, "NSG nsg-cpu\nallow 22 from instructor IP", fc="#fff4e5", ec="#d98c00", fs=8.6, color="#8a5a00")
    box(ax, 4.4, 0.6, 3.2, 1.0, "NSG nsg-gpu\nallow 22 from instructor IP", fc="#fff4e5", ec="#d98c00", fs=8.6, color="#8a5a00")
    box(ax, 9.0, 2.5, 2.8, 1.1, "vm-ai-cpu\nFlask on :5000", fc="#eef4ff", ec=CPU, fs=9, color=NAVY)
    box(ax, 9.0, 0.55, 2.8, 1.1, "vm-ai-gpu\nFlask on :5000", fc="#eef8ec", ec=GPU, fs=9, color=NAVY)
    arrow(ax, 2.8, 2.9, 4.4, 3.05, color=CPU, text="ssh -L 5000:localhost:5000", fs=7.8, toff=(0, 0.3))
    arrow(ax, 2.8, 1.9, 4.4, 1.1, color=GPU, text="ssh -L 5001:localhost:5000", fs=7.8, toff=(0.1, -0.45))
    arrow(ax, 7.6, 3.05, 9.0, 3.05, color=CPU)
    arrow(ax, 7.6, 1.1, 9.0, 1.1, color=GPU)
    ax.text(6.0, 0.15, "Students watch the projected screen, or join with their own SSH tunnel if their IP is added to the NSG.",
            ha="center", fontsize=8.6, color=GREY)
    fig.savefig(IMG / "access-flow.png", dpi=150)
    plt.close(fig)


def software_stack():
    fig, ax = canvas(11, 4.6)
    ax.text(5.5, 4.3, "GPU software stack: what each layer does", ha="center", fontsize=12, fontweight="bold", color=NAVY)
    layers = [("Your application: app.py / benchmark.py", "#ffffff", "pip (requirements.txt)"),
              ("PyTorch + torchvision  (torch 2.5.1+cu121)", "#eef4ff", "pip - CUDA build from download.pytorch.org"),
              ("CUDA runtime, cuBLAS, cuDNN  (CUDA 12.1 libraries)", "#eef8ec", "bundled with the PyTorch wheels (pip)"),
              ("NVIDIA kernel driver  (e.g. 535-server or newer)", "#fde9c8", "apt / ubuntu-drivers  - needs reboot"),
              ("NVIDIA T4 GPU hardware", "#f6d3d3", "provided by the Azure NCasT4_v3 VM")]
    y = 3.5
    for t, c, how in layers:
        box(ax, 0.4, y, 6.4, 0.62, t, fc=c, ec=NAVY, fs=9.5, color=NAVY)
        ax.text(7.05, y + 0.31, how, fontsize=8.8, color=GREY, va="center")
        y -= 0.78
    ax.text(5.5, 0.15, "The CUDA Toolkit (nvcc compiler) is NOT required to run PyTorch models.",
            ha="center", fontsize=9, color="#b42318", fontweight="bold")
    fig.savefig(IMG / "gpu-stack.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    ai_hierarchy()
    cpu_vs_gpu()
    neural_network()
    inference_pipeline()
    training_vs_inference()
    matrix_parallel()
    access_flow()
    software_stack()
    print("Diagrams written to", IMG, "and", DOCS / "Architecture.png")
