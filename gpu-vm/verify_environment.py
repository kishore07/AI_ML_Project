#!/usr/bin/env python3
"""
verify_environment.py - check that Python, PyTorch and the compute device
configured in config.py are ready. Run it after ./install.sh.

  python verify_environment.py
Exit code 0 = ready, 1 = problem found.
"""
import platform
import shutil
import subprocess
import sys

import config


def main() -> int:
    ok = True
    print(f"Python            : {platform.python_version()} ({sys.executable})")
    try:
        import torch
        import torchvision
    except ImportError as exc:
        print(f"FAIL  PyTorch is not installed in this environment: {exc}")
        print("      Activate the virtual environment:  source .venv/bin/activate")
        return 1
    print(f"PyTorch           : {torch.__version__}")
    print(f"torchvision       : {torchvision.__version__}")
    print(f"PyTorch CUDA build: {torch.version.cuda or 'none (CPU-only build)'}")
    print(f"Configured DEVICE : {config.DEVICE}")
    print(f"CPU threads       : {torch.get_num_threads()}")

    if config.DEVICE == "cuda":
        smi = shutil.which("nvidia-smi")
        if not smi:
            print("FAIL  nvidia-smi not found - the NVIDIA driver is not installed (see README step 'Install the NVIDIA driver').")
            ok = False
        else:
            out = subprocess.run([smi, "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
                                 capture_output=True, text=True)
            print(f"nvidia-smi        : {out.stdout.strip() or out.stderr.strip()}")
        if torch.version.cuda is None:
            print("FAIL  The installed PyTorch is CPU-only. Re-run ./install.sh (it installs the CUDA wheel).")
            ok = False
        elif not torch.cuda.is_available():
            print("FAIL  torch.cuda.is_available() is False - driver missing/too old, or the VM needs a reboot.")
            ok = False
        else:
            p = torch.cuda.get_device_properties(0)
            print(f"torch.cuda.is_available(): True")
            print(f"GPU               : {torch.cuda.get_device_name(0)}  {p.total_memory / 2**30:.1f} GB  "
                  f"compute capability {p.major}.{p.minor}")
            print(f"cuDNN             : {torch.backends.cudnn.version()}")
            a = torch.randn(2048, 2048, device="cuda")
            b = (a @ a).sum().item()
            torch.cuda.synchronize()
            print(f"OK    Matrix multiply on the GPU succeeded (checksum {b:.1f})")
    else:
        a = torch.randn(1024, 1024)
        print(f"OK    Matrix multiply on the CPU succeeded (checksum {(a @ a).sum().item():.1f})")

    for mod in ("flask", "PIL", "psutil", "matplotlib"):
        try:
            __import__(mod)
        except ImportError:
            print(f"FAIL  Python package missing: {mod}  (pip install -r requirements.txt)")
            ok = False

    print(f"Dataset folder    : {config.DATASET_DIR} "
          f"({'found' if config.DATASET_DIR.is_dir() else 'NOT FOUND - upload the dataset'})")
    print("\nREADY" if ok else "\nNOT READY - fix the FAIL lines above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
