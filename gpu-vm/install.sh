#!/usr/bin/env bash
# install.sh - GPU VM installer (Ubuntu 22.04 / 24.04, NVIDIA T4).
# Pre-requisite: NVIDIA driver installed and VM rebooted
#                (./install-nvidia-driver.sh, then: sudo reboot).
# Installs Python, creates .venv, installs CUDA-enabled PyTorch + requirements,
# downloads the ResNet-50 weights and verifies CUDA really works.
#
#   chmod +x *.sh && ./install.sh
set -euo pipefail
cd "$(dirname "$0")"

echo "==> [0/5] Checking the NVIDIA driver"
if ! command -v nvidia-smi >/dev/null 2>&1 || ! nvidia-smi >/dev/null 2>&1; then
    echo "ERROR: nvidia-smi is missing or failing - the NVIDIA driver is not working." >&2
    echo "       Run ./install-nvidia-driver.sh, then 'sudo reboot', then run ./install.sh again." >&2
    exit 1
fi
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv

echo "==> [1/5] Installing Ubuntu packages (python3, venv, pip)"
sudo apt-get update -y
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3 python3-venv python3-pip python3-dev build-essential curl

echo "==> [2/5] Creating Python virtual environment in .venv"
if [ ! -d .venv ]; then
    python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip wheel

echo "==> [3/5] Installing CUDA-enabled PyTorch (cu121), torchvision, Flask and other requirements"
echo "     (about 3 GB of downloads - the CUDA runtime and cuDNN come with the PyTorch wheels)"
pip install -r requirements.txt

echo "==> [4/5] Downloading pretrained ResNet-50 weights (about 100 MB, one time only)"
python -c "from classifier import ImageClassifier; print(ImageClassifier._ensure_weights_downloaded())"

echo "==> [5/5] Verifying PyTorch can use the GPU"
python verify_environment.py

echo
echo "Installation complete. Start the application with:  ./run.sh"
echo "Run the command-line benchmark with:                 ./run.sh benchmark"
