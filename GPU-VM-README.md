# GPU VM: what it is, what to install, and how to get it ready for class

This guide is for a GPU virtual machine that was **just created in the Azure portal, with nothing installed
on it yet**. Follow Part 3 the day **before** class. It takes about 30 minutes. In class you then only need
Part 4, which takes about 5 minutes.

---

## Part 1. What is a GPU VM?

A **virtual machine (VM)** is a computer that you rent in an Azure datacenter. A **GPU VM** is a VM that also
has a graphics card (GPU) attached to it.

| | CPU | GPU |
|---|---|---|
| What it is | The computer's main processor | A processor with thousands of small cores |
| Good at | One complex task after another | The same simple calculation on lots of data at once |
| Example | Running the operating system, the web server, reading files | Multiplying large tables of numbers |

An AI model like the one in this lab (ResNet-50, which recognises objects in photos) is millions of
multiplications for every image. A CPU does them a few at a time. A GPU does thousands of them at the same
time. That is why AI workloads run on GPU VMs.

**Our VM:** `Standard_NC4as_T4_v3` = 4 vCPUs, 28 GB RAM and **1 × NVIDIA Tesla T4** GPU with 16 GB of GPU
memory.

**Measured in our test of this lab on Azure (100 photos, ResNet-50):**

| | CPU VM (8 vCPU) | GPU VM (Tesla T4) |
|---|---|---|
| Images per second | 25 | 306 |
| Time per image | about 40 ms | about 3 ms |

The GPU was about **12 to 18 times faster**, and both VMs gave exactly the same answers. Students can use
these CPU numbers as the reference if you run the class with the GPU VM only.

---

## Part 2. What do we need to install, and why?

A new GPU VM is plain Ubuntu Linux. The T4 card is physically attached, but **Ubuntu cannot use it yet**,
because nothing on the VM knows how to talk to it.

```
  Web app (Flask)        <- upload photos in the browser, see results and timings
  ResNet-50 model        <- the pretrained AI model, downloaded once
  PyTorch (CUDA build)   <- the AI library; the CUDA build can send work to the GPU
  NVIDIA driver          <- lets Linux talk to the GPU (provides nvidia-smi)
  Ubuntu Linux           <- already installed by Azure
  Tesla T4 GPU           <- hardware, already attached by Azure
```

| What to install | Why we need it | How |
|---|---|---|
| **NVIDIA driver** | Without it, Linux sees the card but cannot use it. It also installs `nvidia-smi`, the tool that shows GPU usage. | `install-nvidia-driver.sh`, then a reboot |
| **Python and a virtual environment** | The app is written in Python. The virtual environment keeps its libraries separate from the system's. | `install.sh` |
| **PyTorch, CUDA build** | Runs the AI model. Only the *CUDA* build of PyTorch can use the GPU. The normal build always runs on the CPU. It already contains the CUDA libraries it needs, so the separate *CUDA Toolkit* is **not** needed. | `install.sh` |
| **The app and the model weights** | The web page you upload photos to, and the trained ResNet-50 model file (about 100 MB). | `install.sh` |

You only run **two scripts**: `install-nvidia-driver.sh` (followed by a reboot) and `install.sh`.

---

## Part 3. Get the VM ready (do this the day before)

In the commands below, replace:
- `<user>` with the username you chose when you created the VM (for example `devopsuser`)
- `<GPU_IP>` with the VM's **Public IP address**, shown on the VM's *Overview* page in the portal

If you log in with a password, every `ssh` and `scp` command asks for it.

### Step 1: Check the VM in the portal (2 minutes)

| Check | Where in the portal | Must be |
|---|---|---|
| Size | VM > Overview > *Size* | **Standard NC4as T4 v3** |
| Secure Boot | VM > Settings > **Configuration** > *Security type* | **Enable secure boot: unchecked** |
| SSH allowed | VM > Networking > Inbound port rules | Port 22 allowed from your IP (Source: *My IP address*) |
| Disk size | VM > Settings > Disks | At least 30 GiB. 64 GiB or more is comfortable. |

> **Secure Boot must be off.** If it is on, Linux refuses to load the NVIDIA driver and the GPU will not work.
> The portal turns it on by default. To change it: click **Stop** on the Overview page and wait for
> *Stopped (deallocated)*. Then go to **Configuration**, uncheck *Enable secure boot*, click **Save**, and **Start**
> the VM again. Its public IP may change after a stop, so copy it again from the Overview page.

### Step 2: Copy the app to the VM (3 minutes)

Open **Git Bash** on the laptop, inside the `azure-ai-image-classification` folder:

```bash
GPU_IP=<GPU_IP>
ssh -o StrictHostKeyChecking=accept-new <user>@$GPU_IP "mkdir -p ~/azure-ai-image-classification/dataset"
scp -r gpu-vm <user>@$GPU_IP:~/azure-ai-image-classification/
scp -r dataset/gpu-images dataset/dataset-readme.csv <user>@$GPU_IP:~/azure-ai-image-classification/dataset/
```

### Step 3: Install the NVIDIA driver and reboot (about 7 minutes)

```bash
ssh <user>@$GPU_IP
cd ~/azure-ai-image-classification/gpu-vm
chmod +x *.sh
DRIVER_BRANCH=580 ./install-nvidia-driver.sh
sudo reboot
```

> **Always add `DRIVER_BRANCH=580`.** Without it, the script picks the newest driver (620 in December 2026),
> which does not work on Azure's Ubuntu kernel: it installs without errors, but the GPU is not usable after the
> reboot. Driver 580 was tested and works.

### Step 4: Check that the GPU works (1 minute)

Wait about a minute for the reboot, then:

```bash
ssh <user>@$GPU_IP
nvidia-smi
```

You must see a table that lists **Tesla T4** and **16384MiB**. If you do, the driver works.

### Step 5: Install Python, PyTorch and the app (about 8 minutes)

```bash
cd ~/azure-ai-image-classification/gpu-vm
./install.sh
```

It downloads about 3 GB. The last lines must include:

```
torch.cuda.is_available(): True
GPU               : Tesla T4 ...
READY
```

### Step 6: Quick test (2 minutes)

```bash
./run.sh benchmark
```

This classifies the 100 photos with batch sizes 1, 8, 16 and 32, and ends with a results table. On the T4 it
takes about one minute. You should see roughly **140 to 300 images per second** and
`Successful classifications: 100 / 100`.

### Step 7: Stop the VM until class (1 minute)

In the portal, open the VM's **Overview** page, click **Stop** and wait for **Stopped (deallocated)**. A
stopped (deallocated) VM costs almost nothing. A running GPU VM costs money every minute.

> Do not use `sudo shutdown` to stop the VM. It leaves the VM *Stopped* but still *allocated*, and Azure keeps
> billing it. Always use the portal's **Stop** button.

**The VM is now ready.** Everything stays installed while the VM is stopped.

---

## Part 4. In class (5 minutes)

1. **Start the VM:** portal > VM > **Start**. Copy the **Public IP address** again, because it may have changed.
2. **Start the app** on the VM:
   ```bash
   ssh <user>@<GPU_IP>
   cd ~/azure-ai-image-classification/gpu-vm
   tmux new -s app
   ./run.sh
   ```
   Wait for `Model loaded ... on cuda:0`, then press **Ctrl+B**, then **D**. The app keeps running in the
   background after you leave.
3. **Open the app in the browser.** In a **new** Git Bash window, run the command below and leave the window
   open:
   ```bash
   ssh -N -L 5000:localhost:5000 <user>@<GPU_IP>
   ```
   Then open **http://localhost:5000**. The banner at the top shows *Mode: GPU (CUDA)* and *Device: Tesla T4*.
4. **Demo:**
   - On the **Classify** page, upload photos from `dataset/gpu-images`. Try one photo first, then all 100.
     The results page shows the prediction, the confidence and the time taken for each photo.
   - Open the **System** page or the **Benchmark** page.
   - To show the GPU working, open a second SSH window and run `watch -n 1 nvidia-smi` while classifying.
     *GPU-Util* goes up.
5. **After class:** portal > VM > **Stop**. When you no longer need the VM, delete its resource group.

---

## If something goes wrong

| Problem | Fix |
|---|---|
| `ssh` hangs, then *Connection timed out* | Your IP is not allowed. Portal > VM > Networking > edit the SSH rule > Source: *My IP address* > Save. Check that the VM is *Running*. |
| `nvidia-smi`: *couldn't communicate with the NVIDIA driver* | Secure Boot is on (Step 1), or the driver was installed without `DRIVER_BRANCH=580`. Run `sudo apt-get purge -y "*nvidia*620*"`, repeat Step 3, then reboot. |
| `nvidia-smi: command not found` | The driver is not installed. Do Step 3. |
| `install.sh` stops and says the driver is missing | Finish Step 3 and Step 4 first. |
| The app shows a red **DEVICE ERROR** | The GPU is not usable. Fix `nvidia-smi` first, then run `./install.sh` again. |
| Browser: *This site can't be reached* | The tunnel window from Part 4 step 3 is closed, or the app is not running. On the VM, run `tmux attach -t app` to check. |
| *No space left on device* | The disk is too small. Stop the VM, enlarge the OS disk in Settings > Disks (64 GiB), start it, then run `./install.sh` again. |
