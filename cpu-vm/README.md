# CPU VM application (device = cpu)

ResNet-50 image classification on **CPU only**: a Flask web app plus a command-line benchmark.
The code is identical to `../gpu-vm` except for `config.py` (`DEVICE = "cpu"`), `requirements.txt`
(CPU-only PyTorch build) and `install.sh`.

Suggested VM: **Standard_D8as_v5** (8 vCPU, 32 GB RAM), Ubuntu 22.04 LTS. Full Azure steps are in
`../documentation/Azure-VM-Setup.docx`, section 4.

## Expected layout on the VM

```
~/azure-ai-image-classification/
├── cpu-vm/                 ← this folder
└── dataset/
    ├── cpu-images/         ← the 100 images
    └── dataset-readme.csv  ← expected labels (optional, enables accuracy columns)
```

Upload from the laptop (inside the project folder):

```bash
ssh -i ~/.ssh/azure-ai-lab azureuser@<CPU_IP> "mkdir -p ~/azure-ai-image-classification/dataset"
scp -i ~/.ssh/azure-ai-lab -r cpu-vm azureuser@<CPU_IP>:~/azure-ai-image-classification/
scp -i ~/.ssh/azure-ai-lab -r dataset/cpu-images dataset/dataset-readme.csv azureuser@<CPU_IP>:~/azure-ai-image-classification/dataset/
```

## Install

```bash
cd ~/azure-ai-image-classification/cpu-vm
chmod +x *.sh
./install.sh
```

`install.sh` runs `apt-get install python3 python3-venv python3-pip` and creates the virtual environment
`.venv`. It then installs `torch==2.5.1+cpu` and `torchvision==0.20.1+cpu` from the official PyTorch CPU index,
plus Flask, gunicorn, Pillow, psutil, numpy and matplotlib. It downloads the ResNet-50 weights (about 100 MB) and
finishes with `verify_environment.py`, which must print **READY**.

## Run

```bash
tmux new -s app      # optional but recommended: the app keeps running if SSH disconnects
./run.sh             # web app on 0.0.0.0:5000 (gunicorn, 1 worker = 1 model copy)
```

Open it from the laptop through an SSH tunnel: `ssh -i ~/.ssh/azure-ai-lab -N -L 5000:localhost:5000 azureuser@<CPU_IP>`
→ <http://localhost:5000>

| Page | Purpose |
|---|---|
| Classify (`/`) | upload 1–100 images, preview, choose batch size, progress bar |
| Results (`/jobs/<id>`) | summary dashboard, per-image predictions, failed images, CSV download |
| History (`/history`) | all previous jobs (stored in `results/jobs/`) |
| Benchmark (`/benchmark`) | run the dataset benchmark from the browser; download reports |
| System (`/system`) | device/model information and live CPU / RAM utilisation |
| `/health` | JSON health check (`curl localhost:5000/health`) |

## Benchmark

```bash
./run.sh benchmark                       # batch sizes 1,8,16,32 · 3 repetitions · median
./run.sh benchmark --batch-sizes 1,32 --repeats 5
```

Each run writes `benchmark-results.csv`, `predictions.csv`, `performance-summary.txt` and `benchmark.json`
to `results/benchmarks/<timestamp>_cpu/`. Use `compare.py` with the GPU VM's CSV to draw the comparison chart.

## Troubleshooting

| Problem | Fix |
|---|---|
| `No module named torch/flask` | `source .venv/bin/activate`, or re-run `./install.sh` |
| Browser cannot connect | keep the `ssh -L` terminal open; check the app is running (`curl localhost:5000/health` on the VM); for direct access the NSG must allow TCP 5000 from your IP |
| `Address already in use` | another copy is running: `tmux attach -t app` → Ctrl+C, or `pkill -f gunicorn` |
| Model download fails | check outbound HTTPS (NSG `AllowInternetOutBound`), DNS and disk space (`df -h`) |
| `Upload too large` | max 100 files, 10 MB each, 120 MB per request (see `config.py`) |
| Dataset not found on Benchmark page | upload `dataset/cpu-images`, or run with `DATASET_DIR=/path/to/images ./run.sh` |
