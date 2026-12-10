#!/usr/bin/env bash
# install-nvidia-driver.sh - install the NVIDIA data-centre driver on an Azure
# NCasT4_v3 (Tesla T4) Ubuntu VM using Ubuntu's signed, pre-built driver
# packages. Run ONCE, then reboot, then run ./install.sh.
#
#   ./install-nvidia-driver.sh            auto-select the newest *-server branch
#   DRIVER_BRANCH=535 ./install-nvidia-driver.sh   force a specific branch
#
# Note: this installs only the NVIDIA DRIVER. You do NOT need the CUDA Toolkit
# for PyTorch: the PyTorch CUDA wheels bring their own CUDA runtime libraries.
set -euo pipefail

if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then
    echo "NVIDIA driver is already installed and working:"
    nvidia-smi
    exit 0
fi

echo "==> [1/4] Checking that an NVIDIA GPU is attached to this VM"
sudo apt-get update -y
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y pciutils ubuntu-drivers-common
if ! lspci | grep -i nvidia; then
    echo "ERROR: no NVIDIA PCI device found. Is this a GPU VM size (e.g. Standard_NC4as_T4_v3)?" >&2
    exit 1
fi

echo "==> [2/4] Driver branches offered by Ubuntu for compute (GPGPU) use:"
sudo ubuntu-drivers list --gpgpu || true
if [ -z "${DRIVER_BRANCH:-}" ]; then
    DRIVER_BRANCH="$(sudo ubuntu-drivers list --gpgpu 2>/dev/null \
        | grep -oE 'nvidia-driver-[0-9]+-server' | grep -oE '[0-9]+' | sort -n | tail -1 || true)"
    DRIVER_BRANCH="${DRIVER_BRANCH:-535}"
fi
echo "Selected driver branch: ${DRIVER_BRANCH}-server"

echo "==> [3/4] Installing NVIDIA driver ${DRIVER_BRANCH}-server and nvidia-smi utilities"
sudo ubuntu-drivers install --gpgpu "nvidia:${DRIVER_BRANCH}-server"
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y "nvidia-utils-${DRIVER_BRANCH}-server"

echo "==> [4/4] Done. A REBOOT IS REQUIRED to load the driver:"
echo
echo "    sudo reboot"
echo
echo "After reconnecting with SSH, check the GPU with:  nvidia-smi"
echo "Then run:                                         ./install.sh"
