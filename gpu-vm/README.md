# GPU VM application (device = cuda)

ResNet-50 image classification on an **NVIDIA GPU with CUDA**: a Flask web app plus a command-line benchmark.
The code is identical to `../cpu-vm` except for `config.py` (`DEVICE = "cuda"`), `requirements.txt` (CUDA 12.1
build of the same PyTorch version), `install.sh` and the extra `install-nvidia-driver.sh`.

Suggested VM: **Standard_NC4as_T4_v3** (4 vCPU, 28 GB RAM, NVIDIA Tesla T4 16 GB), Ubuntu 22.04 LTS, Trusted
Launch with Secure Boot **disabled**. You need GPU quota (NCASv3_T4 family). Full Azure steps are in
`../documentation/Azure-VM-Setup.docx`, section 5.

> **No silent CPU fallback.** If CUDA is not available, `benchmark.py` exits with an error and the web app shows a
> red *DEVICE ERROR* banner and refuses to classify. After loading, the app also checks that the model's
> parameters are really on `cuda:0`.

## Driver, CUDA runtime, CUDA Toolkit and PyTorch

| Component | Needed? | Installed by |
|---|---|---|
| NVIDIA driver (kernel module, `nvidia-smi`) | **Yes**, version 525 or newer for CUDA 12.x | `install-nvidia-driver.sh`, then reboot |
| CUDA runtime, cuBLAS, cuDNN | **Yes** | automatically by pip, as dependencies of `torch==2.5.1+cu121` |
| CUDA Toolkit (nvcc compiler) | **No** | not installed. Installing it does **not** make a CPU-only PyTorch use the GPU |
| PyTorch CUDA build | **Yes** | `pip install -r requirements.txt` from `https://download.pytorch.org/whl/cu121` |

The *CUDA Version* shown by `nvidia-smi` is the newest CUDA the driver supports. `torch.version.cuda` is the CUDA
runtime PyTorch was built with. Choose builds with the official selector at <https://pytorch.org/get-started/locally/>.

## Install

```bash
cd ~/azure-ai-image-classification/gpu-vm
chmod +x *.sh
./install-nvidia-driver.sh      # newest Ubuntu "-server" driver branch; DRIVER_BRANCH=535 to force one
sudo reboot
# reconnect, then:
nvidia-smi                      # must show "Tesla T4"
cd ~/azure-ai-image-classification/gpu-vm
./install.sh                    # stops with a clear message if nvidia-smi is not working
```

Verify by hand:

```bash
source .venv/bin/activate
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
# 2.5.1+cu121 12.1 True Tesla T4
python verify_environment.py    # READY
```

## Run

```bash
tmux new -s app
./run.sh                        # web app on 0.0.0.0:5000
```

Laptop: `ssh -i ~/.ssh/azure-ai-lab -N -L 5001:localhost:5000 azureuser@<GPU_IP>` → <http://localhost:5001>

Watch the GPU while classifying: `watch -n 1 nvidia-smi` (second SSH session), or open the app's **System** page.

## Benchmark and comparison

```bash
./run.sh benchmark
# copy the CPU VM's benchmark-results.csv here (see the main README), then:
python compare.py --cpu ~/cpu-benchmark-results.csv \
                  --gpu results/benchmarks/<timestamp>_cuda/benchmark-results.csv --output ~/comparison
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `nvidia-smi: command not found` | `./install-nvidia-driver.sh` then `sudo reboot` |
| `NVIDIA-SMI has failed ... couldn't communicate with the driver` | reboot; check `mokutil --sb-state` (Secure Boot must be off) and `dmesg \| grep -i nvidia`; or use the Azure *NvidiaGpuDriverLinux* VM extension |
| `torch.cuda.is_available()` False and `torch.version.cuda` None | CPU-only torch installed: `pip uninstall -y torch torchvision && pip install -r requirements.txt` |
| `torch.cuda.is_available()` False and `torch.version.cuda` 12.1 | driver missing or too old (needs 525+), or no reboot yet |
| `CUDA driver version is insufficient for CUDA runtime version` | upgrade the driver (`DRIVER_BRANCH=<newer> ./install-nvidia-driver.sh`) |
| `CUDA out of memory` | smaller batch size; check `nvidia-smi` for other processes; restart the app |
| `QuotaExceeded` / `SkuNotAvailable` when creating the VM | request NCASv3_T4 quota or use another region |
