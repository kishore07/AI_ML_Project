# CPU VM: what it is, what to install, and how to get it ready for class

This guide is for a CPU virtual machine that was **just created in the Azure portal, with nothing installed
on it yet**. Follow Part 3 the day **before** class. It takes about 15 minutes. In class you then only need
Part 4, which takes about 5 minutes.

The CPU VM is the "before" picture of the lab. It runs **exactly the same app and the same AI model** as the GPU
VM (see `GPU-VM-README.md`), but only on the processor (CPU). Comparing the two shows students why AI uses GPUs.

---

## Part 1. What is a CPU VM?

A **virtual machine (VM)** is a computer that you rent in an Azure datacenter. A **CPU VM** is a normal VM
with no graphics card (GPU): all the work is done by its main processor, the CPU.

| | CPU | GPU |
|---|---|---|
| What it is | The computer's main processor | A processor with thousands of small cores |
| Good at | One complex task after another | The same simple calculation on lots of data at once |
| Example | Running the operating system, the web server, reading files | Multiplying large tables of numbers |

An AI model like the one in this lab (ResNet-50, which recognises objects in photos) is millions of
multiplications for every image. A CPU has only a handful of cores, so it works through them a few at a time.
It still gets the right answer, just more slowly.

**Our VM:** `Standard_D8as_v5` = 8 vCPUs, 32 GB RAM, no GPU. If that size has no quota in your subscription,
`Standard_D8as_v4` is identical for this lab (it is the size we tested with). Any 8-vCPU general-purpose size
works. Write down which one you used.

**Measured in our test of this lab on Azure (100 photos, ResNet-50):**

| | CPU VM (8 vCPU) | GPU VM (Tesla T4) |
|---|---|---|
| Images per second | 25 | 306 |
| Time per image | about 40 ms | about 3 ms |

Both VMs gave exactly the same answers. The GPU was about **12 to 18 times faster**.

---

## Part 2. What do we need to install, and why?

A new CPU VM is plain Ubuntu Linux. Compared with the GPU VM, there is **less to install**: no graphics card
means **no NVIDIA driver**.

```
  Web app (Flask)        <- upload photos in the browser, see results and timings
  ResNet-50 model        <- the pretrained AI model, downloaded once
  PyTorch (CPU build)    <- the AI library; this build runs everything on the CPU
  Ubuntu Linux           <- already installed by Azure
  8 vCPUs                <- hardware, already attached by Azure
```

| What to install | Why we need it | How |
|---|---|---|
| **Python and a virtual environment** | The app is written in Python. The virtual environment keeps its libraries separate from the system's. | `install.sh` |
| **PyTorch, CPU build** | Runs the AI model. The CPU build is much smaller than the GPU (CUDA) build, about 200 MB instead of 3 GB, because it leaves out the GPU libraries. It is the **same PyTorch version** as on the GPU VM, so the comparison is fair. | `install.sh` |
| **The app and the model weights** | The web page you upload photos to, and the trained ResNet-50 model file (about 100 MB). | `install.sh` |
| ~~NVIDIA driver~~ | **Not needed**: there is no GPU on this VM. | - |

You only run **one script**: `install.sh`.

---

## Part 3. Get the VM ready (do this the day before)

In the commands below, replace:
- `<user>` with the username you chose when you created the VM (for example `devopsuser`)
- `<CPU_IP>` with the VM's **Public IP address**, shown on the VM's *Overview* page in the portal

If you log in with a password, every `ssh` and `scp` command asks for it.

### Step 1: Check the VM in the portal (2 minutes)

| Check | Where in the portal | Must be |
|---|---|---|
| Size | VM > Overview > *Size* | **Standard D8as v5** (or D8as v4, or another 8-vCPU size) |
| Image | VM > Overview > *Operating system* | Linux (**Ubuntu 22.04**) |
| SSH allowed | VM > Networking > Inbound port rules | Port 22 allowed from your IP (Source: *My IP address*) |
| Disk size | VM > Settings > Disks | 30 GiB (the default) is enough |

Secure Boot does not matter on the CPU VM: there is no driver to load.

### Step 2: Copy the app to the VM (2 minutes)

Open **Git Bash** on the laptop, inside the `azure-ai-image-classification` folder:

```bash
CPU_IP=<CPU_IP>
ssh -o StrictHostKeyChecking=accept-new <user>@$CPU_IP "mkdir -p ~/azure-ai-image-classification/dataset"
scp -r cpu-vm <user>@$CPU_IP:~/azure-ai-image-classification/
scp -r dataset/cpu-images dataset/dataset-readme.csv <user>@$CPU_IP:~/azure-ai-image-classification/dataset/
```

Note the folder names: `cpu-vm` and `cpu-images`, not the `gpu-` ones.

### Step 3: Install Python, PyTorch and the app (about 5 minutes)

```bash
ssh <user>@$CPU_IP
cd ~/azure-ai-image-classification/cpu-vm
chmod +x *.sh
./install.sh
```

The last lines must include:

```
PyTorch           : 2.5.1+cpu
PyTorch CUDA build: none (CPU-only build)
Configured DEVICE : cpu
OK    Matrix multiply on the CPU succeeded ...
READY
```

*CUDA build: none* is correct here. This VM is meant to run without a GPU.

### Step 4: Quick test (2 minutes)

```bash
./run.sh benchmark
```

This classifies the 100 photos with batch sizes 1, 8, 16 and 32, and ends with a results table. On the CPU it
takes one to two minutes. You should see roughly **17 to 25 images per second** and
`Successful classifications: 100 / 100`.

### Step 5: Stop the VM until class (1 minute)

In the portal, open the VM's **Overview** page, click **Stop** and wait for **Stopped (deallocated)**.

> Do not use `sudo shutdown` to stop the VM. It leaves the VM *Stopped* but still *allocated*, and Azure keeps
> billing it. Always use the portal's **Stop** button.

**The VM is now ready.** Everything stays installed while the VM is stopped.

---

## Part 4. In class (5 minutes)

1. **Start the VM:** portal > VM > **Start**. Copy the **Public IP address** again, because it may have changed.
2. **Start the app** on the VM:
   ```bash
   ssh <user>@<CPU_IP>
   cd ~/azure-ai-image-classification/cpu-vm
   tmux new -s app
   ./run.sh
   ```
   Wait for `Model loaded ... on cpu` and `Warm-up finished`, then press **Ctrl+B**, then **D**.
   (`tmux` keeps the app running even if your SSH window closes. `tmux attach -t app` takes you back to it.)
3. **Open the app in the browser.** Choose **one** option:
   - **Option A, SSH tunnel:** in a **new** Git Bash window, run the command below, leave the window open, then
     open **http://localhost:5000**:
     ```bash
     ssh -N -L 5000:localhost:5000 <user>@<CPU_IP>
     ```
   - **Option B, open port 5000:** portal > VM > Networking > **Create port rule** > *Inbound port rule*.
     Set Source **My IP address** (never *Any*: the app has no login), Destination port **5000**, Protocol
     TCP, Action Allow. Then open **http://<CPU_IP>:5000**.

   The banner at the top shows *Mode: CPU* and the processor name.
4. **Demo:** on the **Classify** page, upload all 100 photos from `dataset/cpu-images`. Use batch size 1, then
   batch size 32, and look at *Throughput (img/s)* on the results page.
5. **After class:** portal > VM > **Stop**. When you no longer need the VM, delete its resource group.

### Showing CPU and GPU side by side

If both VMs are running, open both apps in two browser tabs and upload the same 100 photos with the same batch
size to each.
- **With tunnels:** the CPU VM stays on port 5000. Give the GPU VM local port **5001**:
  `ssh -N -L 5001:localhost:5000 <user>@<GPU_IP>`, then open http://localhost:5001.
- **With Option B:** just open `http://<CPU_IP>:5000` and `http://<GPU_IP>:5000`.

The prediction for each photo is identical. Only the time is different.

---

## If something goes wrong

| Problem | Fix |
|---|---|
| `ssh` hangs, then *Connection timed out* | Your IP is not allowed. Portal > VM > Networking > edit the SSH rule > Source: *My IP address* > Save. Check that the VM is *Running*. |
| `./run.sh: Permission denied` | You skipped `chmod +x *.sh` in Step 3. |
| `ERROR: virtual environment not found` | `install.sh` did not finish. Run `./install.sh` again. |
| `No such file or directory: .../dataset/cpu-images` | The dataset was not copied, or `gpu-images` was copied instead. Repeat Step 2. |
| Browser: *This site can't be reached* | Option A: the tunnel window is closed. Option B: check the port 5000 rule and your IP. On the VM, run `tmux attach -t app` to check that the app is running. |
| CPU utilisation shows only about 50% | Normal. PyTorch uses one thread per physical CPU core: 4 cores, 8 vCPUs. |
| The CPU is "slow" | That is the point of the lab. Compare with the GPU VM's numbers. |
