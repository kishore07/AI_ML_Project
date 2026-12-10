# Azure AI Image Classification – CPU vs GPU Performance Comparison

A classroom-ready Azure AI infrastructure practical. Students upload the **same 100 photographs** to two Azure
Ubuntu VMs, one **CPU-only** and one with an **NVIDIA T4 GPU**. Both VMs run the **same pretrained ResNet-50 model**
with the same code and settings, so students can see and measure why AI workloads use GPU VMs.

Everything runs locally on the VMs: Python, Flask, PyTorch and torchvision. There is no Docker, no Kubernetes and
no external AI API.

![Architecture](documentation/Architecture.png)

---

## 1. What is in this folder

```
azure-ai-image-classification/
├── dataset/
│   ├── cpu-images/            100 photos, image001.jpg … image100.jpg (224×224 JPEG)
│   ├── gpu-images/            byte-identical copies of the same 100 photos
│   └── dataset-readme.csv     filename → expected category, ImageNet class, source, SHA-256
├── cpu-vm/                    complete app for the CPU VM   (DEVICE = "cpu")
├── gpu-vm/                    complete app for the GPU VM   (DEVICE = "cuda")
│   ├── app.py                 Flask web application (upload, results, history, benchmark, system pages)
│   ├── classifier.py          ResNet-50 loading, preprocessing, timed inference, device checks
│   ├── pipeline.py            batch loop shared by the web app and the benchmark
│   ├── benchmark.py           warm-up + ≥3 repetitions × batch sizes 1/8/16/32, median, CSV/TXT reports
│   ├── compare.py             CPU-vs-GPU chart + comparison table from the two benchmark CSVs
│   ├── monitor.py             CPU (psutil) and GPU (nvidia-smi) utilisation sampling
│   ├── reports.py             CSV writers (formula-injection safe)
│   ├── verify_environment.py  checks Python, PyTorch, CUDA, packages and dataset
│   ├── config.py              the ONLY Python file that differs between cpu-vm and gpu-vm
│   ├── requirements.txt       pinned versions (CPU wheel vs CUDA 12.1 wheel of the same PyTorch)
│   ├── install.sh             installs everything into a Python virtual environment (.venv)
│   ├── install-nvidia-driver.sh   (gpu-vm only) installs the NVIDIA data-centre driver
│   ├── run.sh                 ./run.sh (web app) · ./run.sh benchmark · ./run.sh verify
│   ├── templates/ static/     Bootstrap 5 UI (Bootstrap is bundled locally, no CDN needed)
│   └── README.md
├── documentation/
│   ├── AI-Fundamentals.docx           34 AI terms + CPU/GPU, training/inference, Azure deployment
│   ├── Azure-VM-Setup.docx            architecture, networking, CPU VM and GPU VM step by step, troubleshooting
│   ├── Azure-Portal-VM-Setup.docx     the same CPU VM and GPU VM setup using the Azure portal instead of the CLI
│   ├── CPU-GPU-Comparison-Lab.docx    fairness design, instructor guide, worksheet, questions, cleanup
│   ├── Architecture.png
│   └── src/                           scripts that regenerate the diagrams and the .docx files
├── scripts/build_dataset.py   rebuilds the dataset reproducibly (fixed list + seed 42)
└── sample-results/            a real benchmark run on a laptop CPU, to show what the output looks like (NOT Azure)
```

Check that the two applications differ only where they should:

```bash
diff -rq cpu-vm gpu-vm
# Files cpu-vm/README.md and gpu-vm/README.md differ          (instructions)
# Files cpu-vm/config.py and gpu-vm/config.py differ          (DEVICE cpu/cuda, dataset folder)
# Only in gpu-vm: install-nvidia-driver.sh
# Files cpu-vm/install.sh and gpu-vm/install.sh differ        (GPU version checks the driver first)
# Files cpu-vm/requirements.txt and gpu-vm/requirements.txt differ   (torch 2.5.1+cpu vs 2.5.1+cu121)
```

## 2. The dataset

* 100 real photographs, all different, resized and centre-cropped to **224 × 224 JPEG**. They cover dogs, cats,
  birds, cars, motorcycles/scooters, bicycles, apples, bananas, oranges, bottles, chairs, laptops, a mobile phone,
  shoes, flowers, wild animals, food and everyday objects.
* Each photo belongs to one of the 1,000 ImageNet classes, so ResNet-50 is able to recognise it. Expected labels are
  in `dataset/dataset-readme.csv`. Because these are ImageNet's own names, an apple is listed as *Granny Smith*
  and a motorcycle as *moped* or *motor scooter*.
* Source: the public [ImageNet sample images](https://github.com/EliSchwartz/imagenet-sample-images) collection,
  one example per ImageNet class. ImageNet images are for **non-commercial research and educational use**.
* To rebuild: `pip install pillow requests && python scripts/build_dataset.py`. The image list is fixed and the
  order is shuffled with seed 42, so the result is the same every time. The script checks that both folders are
  identical.

## 3. Quick start (full detail in `documentation/Azure-VM-Setup.docx`)

> Prefer clicking through the Azure portal instead of the CLI? Follow `documentation/Azure-Portal-VM-Setup.docx`.
> It creates the same resources with the same names.

Run these on the instructor laptop in **Bash** (Git Bash or WSL on Windows, Terminal on macOS/Linux) with the
Azure CLI installed.

```bash
# ---- variables -------------------------------------------------------------
RG=rg-ai-cpu-gpu-lab; LOCATION=eastus; VNET=vnet-ai-lab; ADMIN=azureuser
SSH_KEY=~/.ssh/azure-ai-lab
MY_IP=203.0.113.10          # your laptop's public IP: open https://api.ipify.org

az login
ssh-keygen -t rsa -b 4096 -f $SSH_KEY -N ""

# ---- network: RG, VNet, two subnets, two NSGs (SSH from your IP only) ------
az group create -n $RG -l $LOCATION -o table
az network vnet create -g $RG -n $VNET --address-prefixes 10.50.0.0/16 \
  --subnet-name snet-cpu --subnet-prefixes 10.50.1.0/24 -o none
az network vnet subnet create -g $RG --vnet-name $VNET -n snet-gpu --address-prefixes 10.50.2.0/24 -o none
for NSG in nsg-cpu nsg-gpu; do
  az network nsg create -g $RG -n $NSG -o none
  az network nsg rule create -g $RG --nsg-name $NSG -n Allow-SSH-Instructor --priority 100 \
    --direction Inbound --access Allow --protocol Tcp \
    --source-address-prefixes $MY_IP/32 --destination-port-ranges 22 -o none
done
az network vnet subnet update -g $RG --vnet-name $VNET -n snet-cpu --network-security-group nsg-cpu -o none
az network vnet subnet update -g $RG --vnet-name $VNET -n snet-gpu --network-security-group nsg-gpu -o none

# ---- CPU VM ---------------------------------------------------------------
az vm create -g $RG -n vm-ai-cpu --image Ubuntu2204 --size Standard_D8as_v5 \
  --vnet-name $VNET --subnet snet-cpu --nsg "" --public-ip-sku Standard \
  --admin-username $ADMIN --ssh-key-values $SSH_KEY.pub --os-disk-size-gb 64 -o table
CPU_IP=$(az vm show -d -g $RG -n vm-ai-cpu --query publicIps -o tsv)

# ---- GPU VM (check quota first) -------------------------------------------
az vm list-skus -l $LOCATION --size Standard_NC4as_T4_v3 --all -o table
az vm list-usage -l $LOCATION -o table | grep -i NCASv3_T4
az vm create -g $RG -n vm-ai-gpu --image Ubuntu2204 --size Standard_NC4as_T4_v3 \
  --vnet-name $VNET --subnet snet-gpu --nsg "" --public-ip-sku Standard \
  --admin-username $ADMIN --ssh-key-values $SSH_KEY.pub --os-disk-size-gb 128 \
  --security-type TrustedLaunch --enable-secure-boot false --enable-vtpm true -o table
GPU_IP=$(az vm show -d -g $RG -n vm-ai-gpu --query publicIps -o tsv)

# ---- upload the app + dataset (run inside this folder) ----------------------
for T in "cpu $CPU_IP" "gpu $GPU_IP"; do set -- $T
  ssh -i $SSH_KEY -o StrictHostKeyChecking=accept-new $ADMIN@$2 "mkdir -p ~/azure-ai-image-classification/dataset"
  scp -i $SSH_KEY -r $1-vm $ADMIN@$2:~/azure-ai-image-classification/
  scp -i $SSH_KEY -r dataset/$1-images dataset/dataset-readme.csv $ADMIN@$2:~/azure-ai-image-classification/dataset/
done
```

**On the CPU VM** (`ssh -i ~/.ssh/azure-ai-lab azureuser@$CPU_IP`):

```bash
cd ~/azure-ai-image-classification/cpu-vm && chmod +x *.sh
./install.sh                 # apt packages, .venv, CPU PyTorch, Flask, weights, verification
tmux new -s app              # then inside tmux: ./run.sh   (web app on port 5000; detach: Ctrl+B then D)
./run.sh benchmark           # 100 images × batch sizes 1/8/16/32 × 3 repetitions, median
```

**On the GPU VM** (`ssh -i ~/.ssh/azure-ai-lab azureuser@$GPU_IP`):

```bash
cd ~/azure-ai-image-classification/gpu-vm && chmod +x *.sh
./install-nvidia-driver.sh && sudo reboot      # reconnect after ~1 minute
nvidia-smi                                     # must list "Tesla T4"
cd ~/azure-ai-image-classification/gpu-vm
./install.sh                 # .venv, CUDA 12.1 PyTorch, Flask, weights, verifies torch.cuda.is_available()
tmux new -s app              # then inside tmux: ./run.sh
./run.sh benchmark
watch -n 1 nvidia-smi        # in a second SSH session while classifying
```

**Open both applications** from the laptop through SSH tunnels. No web port is exposed to the Internet.

```bash
ssh -i ~/.ssh/azure-ai-lab -N -L 5000:localhost:5000 azureuser@$CPU_IP   # → http://localhost:5000 (CPU, blue)
ssh -i ~/.ssh/azure-ai-lab -N -L 5001:localhost:5000 azureuser@$GPU_IP   # → http://localhost:5001 (GPU, green)
```

**Compare** (on the GPU VM, after copying the CPU VM's `benchmark-results.csv` to it):

```bash
python compare.py --cpu ~/cpu-benchmark-results.csv --gpu results/benchmarks/<run>_cuda/benchmark-results.csv --output ~/comparison
# → CPU-vs-GPU-comparison.png, comparison.csv, comparison-summary.txt
```

## 4. Application features

| Feature | Where |
|---|---|
| Single and multiple upload (up to 100 per request), drag & drop, preview before classifying | Classify page |
| Filename, predicted category, confidence %, other top-5 candidates, per-image preprocessing and inference time | Results page |
| Total inference time, total server processing time, average per image, images/second | Summary dashboard |
| CPU or GPU execution mode, device name, model name, weights, PyTorch version, model load time | Top banner, System page |
| CPU utilisation, GPU utilisation and GPU memory (avg/peak during the job, plus live view) | Dashboard, System page |
| Upload progress bar, then a classification progress bar (`n / total`) | Classify page |
| Unsupported or corrupt files rejected with a clear reason and listed separately | "Failed images" table |
| Downloadable `predictions.csv` per job; job history that survives restarts | Results, History |
| Benchmark from the browser (batch sizes, repetitions) with downloadable reports | Benchmark page |

**Secure upload handling:** only `.jpg`, `.jpeg` and `.png` names are accepted, and the file content is checked
with Pillow (the real format must be JPEG or PNG). Limits are 10 MB per file, 120 MB per request and 100 files.
Uploads are stored under random names in a private temporary folder that is deleted after the job. Uploaded
content is never executed. Thumbnails are re-encoded. Error messages never show server paths. CSV cells are
protected against spreadsheet formula injection. The app binds port 5000, which should be reached through an SSH
tunnel or an NSG rule limited to `/32`.

## 5. Fair CPU vs GPU comparison

* Same code (`diff -r` shows only `config.py`, `requirements.txt` and `install.sh` differ). Same ResNet-50 and
  same **IMAGENET1K_V2** weights; the weights SHA-256 is recorded in every report. Same dataset (fingerprint
  recorded). Same 224×224 preprocessing, FP32 precision, `eval()` + `inference_mode()`, and the same batch sizes.
* The device is set explicitly (`cpu` / `cuda`). On the GPU VM the app **refuses to run** if CUDA is unavailable,
  with no silent CPU fallback. It also checks after loading that the model parameters really are on `cuda:0`.
* GPU timings are bracketed by `torch.cuda.synchronize()`. Warm-up batches run before measuring. There are at
  least 3 repetitions and the **median** is reported. Jobs run one at a time.
* Metrics are recorded separately: model load, preprocessing, inference, total processing, average per image,
  images/s (end-to-end and inference-only), CPU %, GPU %, GPU memory and number of successes.
* Note: the GPU VM has 4 vCPUs and the CPU VM has 8. JPEG decoding and preprocessing are CPU work on **both** VMs,
  so the *inference-only* columns isolate the processor that runs the model.

> Predictions and confidence scores are the model's best guess and are **not guaranteed to be correct**.

## 6. What has been tested

| Test | Result |
|---|---|
| CPU application on a Windows laptop (Python 3.12, the pinned requirements, torch 2.5.1+cpu) | ✅ single upload, 97 images + 3 bad files, CSV, history, browser benchmark, system page, error pages |
| `benchmark.py` on that laptop CPU (100 images × 1/8/16/32 × 3) | ✅ 100/100 classified; 95/100 top-1 and 99/100 top-5 match the expected label |
| GPU code without CUDA | ✅ refuses with a clear "will NOT fall back to CPU" error (CLI exit code 2, red banner in the app, HTTP 503 from the API) |
| GPU execution on an NVIDIA GPU | ❌ **not tested**: no NVIDIA GPU was available while building this project. Run the GPU VM steps to get real GPU numbers |
| Azure deployment (`az` commands, Ubuntu `install.sh`) | Written for Ubuntu 22.04 and syntax-checked (`bash -n`). Not run on Azure as part of building this project |

`sample-results/local-laptop-cpu-test/` contains the laptop CPU run. It shows what the reports look like. It is
**not** an Azure measurement and must not be used as lab results.

## 7. Cleanup and cost control

```bash
# 1. stop the app on each VM:  tmux attach -t app  → Ctrl+C
# 2. deallocate (stops compute billing; GPU VMs are expensive - do this right after the demo)
az vm deallocate -g rg-ai-cpu-gpu-lab -n vm-ai-gpu
az vm deallocate -g rg-ai-cpu-gpu-lab -n vm-ai-cpu
az vm list -d -g rg-ai-cpu-gpu-lab --query "[].{name:name, state:powerState}" -o table
# 3. after the class, delete everything (VMs, disks, public IPs, NICs, NSGs, VNet)
az group delete -n rg-ai-cpu-gpu-lab --yes --no-wait
```

* **Stopping the app** only ends the Python process. The VM is still billed.
* **`sudo shutdown` inside Ubuntu** leaves the VM *Stopped* but still **allocated**, so compute is still billed.
  Use `az vm deallocate` or the Portal's *Stop* button, which gives *Stopped (deallocated)*.
* After deallocation, **OS disks** and **Standard public IPs** still cost money until the resource group is deleted.
* Safety net: `az vm auto-shutdown -g rg-ai-cpu-gpu-lab -n vm-ai-gpu --time 1730` (UTC).

## 8. Regenerating the documentation

```bash
pip install python-docx matplotlib
python documentation/src/build_docs.py    # diagrams + the four .docx files
```

The table of contents in each `.docx` file is filled in. If you regenerate the files, open them in Word, then
right-click the contents and choose **Update Field**.
