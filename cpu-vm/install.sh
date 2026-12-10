#!/usr/bin/env bash
# install.sh - CPU VM installer (Ubuntu 22.04 / 24.04).
# Installs Python, creates .venv, installs CPU-only PyTorch + requirements,
# downloads the ResNet-50 weights and verifies the environment.
#
#   chmod +x install.sh run.sh && ./install.sh
set -euo pipefail
cd "$(dirname "$0")"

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

echo "==> [3/5] Installing CPU-only PyTorch, torchvision, Flask and other requirements"
pip install -r requirements.txt

echo "==> [4/5] Downloading pretrained ResNet-50 weights (about 100 MB, one time only)"
python -c "from classifier import ImageClassifier; print(ImageClassifier._ensure_weights_downloaded())"

echo "==> [5/5] Verifying the environment"
python verify_environment.py

echo
echo "Installation complete. Start the application with:  ./run.sh"
echo "Run the command-line benchmark with:                 ./run.sh benchmark"
