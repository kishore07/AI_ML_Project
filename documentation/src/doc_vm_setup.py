"""Azure-VM-Setup.docx - architecture, networking, CPU VM and GPU VM installation."""
from docx_helpers import Doc, IMG

VARS = r"""# ---- Lab variables: edit MY_IP, keep the rest -------------------------
RG=rg-ai-cpu-gpu-lab
LOCATION=eastus                 # a region where Standard_NC4as_T4_v3 is available (see Step G1)
VNET=vnet-ai-lab
ADMIN=azureuser
SSH_KEY=~/.ssh/azure-ai-lab
MY_IP=203.0.113.10              # YOUR laptop's public IP - open https://api.ipify.org in your browser"""


def build(path):
    d = Doc("Azure VM Setup Guide",
            "CPU VM and GPU VM for the Azure AI Image Classification - CPU vs GPU practical",
            ["Audience: instructor and students (Azure fundamentals, VMs, VNets, NSGs, NAT Gateway completed).",
             "Platform: Microsoft Azure · Ubuntu 22.04 LTS · Python virtual environments · Azure CLI."],
            "Azure VM Setup Guide · Azure AI Image Classification - CPU vs GPU Lab")

    # ------------------------------------------------------------ overview
    d.h1("1. Architecture")
    d.figure("architecture.png", 16.4, "Figure 1 - Lab architecture (documentation/Architecture.png)")
    d.p("Both VMs live in one resource group and one virtual network, each in its own subnet with its own "
        "network security group. Each VM runs an identical Flask application and the identical ResNet-50 model; "
        "only the PyTorch device differs (`cpu` vs `cuda`).")
    d.table(["Resource", "Name / value", "Purpose in this lab"], [
        ["Resource group", "rg-ai-cpu-gpu-lab", "Container for every lab resource. Deleting it deletes everything."],
        ["Virtual network (VNet)", "vnet-ai-lab - 10.50.0.0/16",
         "Private network for both VMs. VMs in the same VNet can reach each other on private IPs."],
        ["Subnet", "snet-cpu 10.50.1.0/24 · snet-gpu 10.50.2.0/24",
         "Separate address ranges so each VM type has its own security boundary and rules."],
        ["NSG", "nsg-cpu · nsg-gpu (attached to the subnets)",
         "Stateful firewall. Inbound: SSH 22 only from the instructor IP (optionally 5000). Outbound: default "
         "'AllowInternetOutBound' lets the VMs download packages."],
        ["Public IP", "Standard SKU, one per VM", "Lets the instructor reach the VM over SSH from the Internet. "
         "Also gives the VM outbound Internet access."],
        ["SSH", "TCP 22, key-based login (no passwords)",
         "Encrypted remote shell for administration, file copy (scp) and tunnels to the web app."],
        ["CPU VM", "vm-ai-cpu · Standard_D8as_v5 · 8 vCPU · 32 GB", "Runs PyTorch on the CPU (device=cpu)."],
        ["GPU VM", "vm-ai-gpu · Standard_NC4as_T4_v3 · 4 vCPU · 28 GB · NVIDIA T4 16 GB",
         "Runs PyTorch on the GPU (device=cuda)."],
    ], widths=[3.2, 5.3, 7.9])

    d.h2("Network flow")
    d.numbered([
        "The instructor's laptop connects to each VM's **public IP on TCP 22 (SSH)**. The NSG allows this only "
        "from the instructor's own public IP (/32); everything else is denied by the default `DenyAllInBound` rule.",
        "The web application listens on **port 5000** inside each VM. The recommended way to open it is an "
        "**SSH tunnel** (`ssh -L`), which carries the web traffic inside the encrypted SSH connection - no extra "
        "port is exposed to the Internet.",
        "Optionally, an NSG rule can allow **TCP 5000 only from the instructor IP**. Never open 5000 to `*` / "
        "`Internet`: the lab application has no login and is meant for a classroom demonstration.",
        "**Outbound**: the VMs download Ubuntu packages, the NVIDIA driver, Python wheels and the model weights "
        "over HTTPS. The NSG default rule `AllowInternetOutBound` permits this, and the public IP provides the "
        "outbound path. (If you remove the public IPs and use Azure Bastion instead, attach a **NAT Gateway** to "
        "the subnets for outbound access - newer VNets do not provide implicit 'default outbound access'.)",
        "Inside the VNet the two VMs can talk on private IPs (default rule `AllowVnetInBound`) - you can "
        "demonstrate this with `curl http://<cpu-private-ip>:5000/health` from the GPU VM.",
    ])
    d.figure("access-flow.png", 15.5, "Figure 2 - How the instructor and students reach both applications")

    d.h2("How students access both applications")
    d.bullets([
        "**Instructor-led (recommended):** the instructor opens two SSH tunnels and two browser tabs - "
        "`http://localhost:5000` (CPU VM) and `http://localhost:5001` (GPU VM) - and projects them side by side.",
        "**Students with their own tunnel:** add each student's public IP to the SSH rule "
        "(`--source-address-prefixes ip1/32 ip2/32 ...`) and share the private key securely - or better, add each "
        "student's own public key to `~/.ssh/authorized_keys` on the VMs.",
        "**Direct browser access (optional):** allow TCP 5000 from specific IPs only, then browse "
        "`http://<public-ip>:5000`. Remove the rule after the class.",
    ])
    d.callout("danger", "Do not expose the Flask application to the whole Internet. It has no authentication, "
                        "and anyone who finds the port could upload files and consume your (expensive) GPU time.")

    # --------------------------------------------------------------- prerequisites
    d.page_break()
    d.h1("2. Prerequisites (instructor laptop)")
    d.bullets([
        "An Azure subscription where you can create VMs, plus **GPU quota** for the NCASv3_T4 family (see Step G1).",
        "**Azure CLI** (`az --version`) - or use Azure Cloud Shell (Bash). The guide uses Bash syntax: on Windows "
        "use **Git Bash** or **WSL**, on macOS/Linux the normal terminal.",
        "An **SSH client** (`ssh`, `scp`) - built into Windows 10/11, macOS and Linux.",
        "This project folder `azure-ai-image-classification/` on the laptop (it contains `cpu-vm/`, `gpu-vm/` "
        "and `dataset/`).",
    ])
    d.callout("note", ["If you use **Azure Cloud Shell**, the SSH key is created inside Cloud Shell, and the "
                       "project files must be uploaded to Cloud Shell first (Upload button). `MY_IP` must still be "
                       "your **laptop's** public IP (Cloud Shell has a different IP).",
                       "Portal users: every CLI step has a Portal equivalent (Create a resource > Virtual network / "
                       "Network security group / Virtual machine) with the same names and values."])
    d.h2("Set the lab variables (run in every new terminal)")
    d.code(VARS)
    d.code("az login\naz account show --output table          # check the correct subscription is selected\n"
           "# az account set --subscription \"<subscription name or id>\"\n\n"
           "# Create an SSH key pair for the lab (press Enter if asked for a passphrase, or set one)\n"
           "ssh-keygen -t rsa -b 4096 -f ~/.ssh/azure-ai-lab -N \"\"", "Sign in and create an SSH key")

    # ---------------------------------------------------------------- network
    d.h1("3. Shared network (resource group, VNet, subnets, NSGs)")
    d.h2("Step N1 - Create the resource group")
    d.code("az group create --name $RG --location $LOCATION --output table")
    d.h2("Step N2 - Create the virtual network and the two subnets")
    d.code("az network vnet create --resource-group $RG --name $VNET \\\n"
           "  --address-prefixes 10.50.0.0/16 \\\n"
           "  --subnet-name snet-cpu --subnet-prefixes 10.50.1.0/24 --output table\n\n"
           "az network vnet subnet create --resource-group $RG --vnet-name $VNET \\\n"
           "  --name snet-gpu --address-prefixes 10.50.2.0/24 --output table")
    d.h2("Step N3 - Create the NSGs and allow SSH only from your IP")
    d.code("for NSG in nsg-cpu nsg-gpu; do\n"
           "  az network nsg create --resource-group $RG --name $NSG --output none\n"
           "  az network nsg rule create --resource-group $RG --nsg-name $NSG \\\n"
           "    --name Allow-SSH-Instructor --priority 100 --direction Inbound --access Allow \\\n"
           "    --protocol Tcp --source-address-prefixes $MY_IP/32 --destination-port-ranges 22 --output none\n"
           "done\n\n"
           "# Attach each NSG to its subnet\n"
           "az network vnet subnet update -g $RG --vnet-name $VNET -n snet-cpu --network-security-group nsg-cpu -o none\n"
           "az network vnet subnet update -g $RG --vnet-name $VNET -n snet-gpu --network-security-group nsg-gpu -o none")
    d.h2("Step N4 - (Optional) allow the web port 5000 from your IP only")
    d.p("Skip this if you use SSH tunnels (recommended).")
    d.code("for NSG in nsg-cpu nsg-gpu; do\n"
           "  az network nsg rule create --resource-group $RG --nsg-name $NSG \\\n"
           "    --name Allow-Flask-Instructor --priority 110 --direction Inbound --access Allow \\\n"
           "    --protocol Tcp --source-address-prefixes $MY_IP/32 --destination-port-ranges 5000 --output none\n"
           "done")
    d.h2("Step N5 - Check outbound Internet access is allowed")
    d.p("No rule is needed: every NSG contains the default rule `AllowInternetOutBound` (priority 65001). List the "
        "rules to show the class:")
    d.code("az network nsg rule list -g $RG --nsg-name nsg-cpu --include-default --output table")

    # ------------------------------------------------------------------ CPU VM
    d.page_break()
    d.h1("4. CPU VM - step-by-step installation")
    d.table(["Setting", "Value"], [
        ["VM name", "vm-ai-cpu"], ["Size", "Standard_D8as_v5 (8 vCPUs, 32 GB RAM, no GPU)"],
        ["Image", "Ubuntu Server 22.04 LTS (Gen2) - CLI alias `Ubuntu2204`"],
        ["Network", "vnet-ai-lab / snet-cpu, Standard public IP, subnet NSG nsg-cpu"],
        ["OS disk", "64 GB"], ["Login", "SSH key ~/.ssh/azure-ai-lab, user azureuser"],
    ], widths=[4.0, 12.4])
    d.h2("Step C1 - Create the Ubuntu VM")
    d.code("az vm create --resource-group $RG --name vm-ai-cpu \\\n"
           "  --image Ubuntu2204 --size Standard_D8as_v5 \\\n"
           "  --vnet-name $VNET --subnet snet-cpu --nsg \"\" --public-ip-sku Standard \\\n"
           "  --admin-username $ADMIN --ssh-key-values $SSH_KEY.pub \\\n"
           "  --os-disk-size-gb 64 --output table\n\n"
           "CPU_IP=$(az vm show -d -g $RG -n vm-ai-cpu --query publicIps -o tsv)\n"
           "echo \"CPU VM public IP: $CPU_IP\"")
    d.callout("note", "`--nsg \"\"` stops Azure from creating a second NSG on the network card; the subnet NSG "
                      "(nsg-cpu) already protects the VM. If D8as_v5 is unavailable, any 8-vCPU general-purpose "
                      "size (e.g. Standard_D8s_v5) works - record which size you used.")
    d.h2("Step C2 - Connect using SSH")
    d.code("ssh -i $SSH_KEY $ADMIN@$CPU_IP\n# type 'yes' the first time to trust the host key\n# type 'exit' to disconnect")
    d.h2("Step C3 - Upload the CPU application and the cpu-images dataset (from the laptop)")
    d.p("Run these in a terminal on your laptop, inside the `azure-ai-image-classification` folder:")
    d.code("ssh -i $SSH_KEY $ADMIN@$CPU_IP \"mkdir -p ~/azure-ai-image-classification/dataset\"\n"
           "scp -i $SSH_KEY -r cpu-vm $ADMIN@$CPU_IP:~/azure-ai-image-classification/\n"
           "scp -i $SSH_KEY -r dataset/cpu-images dataset/dataset-readme.csv \\\n"
           "    $ADMIN@$CPU_IP:~/azure-ai-image-classification/dataset/")
    d.h2("Step C4 - Update Ubuntu, install Python, create the virtual environment and install everything")
    d.p("`install.sh` performs all the installation steps and then verifies the environment. On the VM:")
    d.code("cd ~/azure-ai-image-classification/cpu-vm\nchmod +x *.sh\n./install.sh")
    d.p("What `install.sh` does - the same commands if you prefer to type them yourself:")
    d.code("sudo apt-get update && sudo apt-get -y upgrade              # update Ubuntu\n"
           "sudo apt-get install -y python3 python3-venv python3-pip     # Python, venv and pip\n"
           "python3 -m venv .venv                                        # create the virtual environment\n"
           "source .venv/bin/activate                                    # activate it (prompt shows (.venv))\n"
           "python -m pip install --upgrade pip wheel\n"
           "# CPU-only PyTorch from the official PyTorch index, then Flask and the other requirements\n"
           "pip install -r requirements.txt\n"
           "python verify_environment.py                                 # must end with READY")
    d.callout("note", "requirements.txt pins `torch==2.5.1+cpu` and `torchvision==0.20.1+cpu` from "
                      "https://download.pytorch.org/whl/cpu - the CPU-only build is much smaller than the CUDA build. "
                      "The GPU VM uses the same versions, CUDA variant.")
    d.h2("Step C5 - Start the Flask application")
    d.code("sudo apt-get install -y tmux          # keeps the app running if SSH disconnects\n"
           "tmux new -s app\n"
           "./run.sh\n"
           "# wait for: [startup] Warm-up finished ... and 'Listening at: http://0.0.0.0:5000'\n"
           "# detach from tmux with Ctrl+B then D; re-attach later with: tmux attach -t app")
    d.h2("Step C6 - Open the application in a browser")
    d.p("Option A - SSH tunnel (recommended). In a new laptop terminal:")
    d.code("ssh -i $SSH_KEY -N -L 5000:localhost:5000 $ADMIN@$CPU_IP\n# leave it running, then browse to http://localhost:5000")
    d.p("Option B - only if you created the port 5000 rule in Step N4: browse to `http://<CPU_IP>:5000`.")
    d.h2("Step C7 - Upload one image")
    d.numbered(["Click **Choose images...** and select `dataset/cpu-images/image004.jpg` from the laptop.",
                "Check the preview, leave batch size 16 and click **Classify**.",
                "Note the predicted category, confidence, inference time and total processing time."])
    d.h2("Step C8 - Upload 100 images")
    d.numbered(["Click **Clear**, then **Choose images...**, open `dataset/cpu-images`, press Ctrl+A and Open.",
                "Choose the batch size (start with 16), click **Classify** and watch the progress bar.",
                "Review the summary dashboard, scroll through predictions, and **Download CSV report**."])
    d.h2("Step C9 - Generate the benchmark report")
    d.p("Either open the **Benchmark** page and click **Start benchmark**, or in a second SSH session:")
    d.code("cd ~/azure-ai-image-classification/cpu-vm\n./run.sh benchmark            # batch sizes 1,8,16,32 · 3 repetitions · median\n"
           "ls results/benchmarks/        # one folder per run, e.g. 20260115-093012_cpu/\n"
           "cat results/benchmarks/*_cpu/performance-summary.txt")
    d.p("Each run folder contains `benchmark-results.csv`, `predictions.csv`, `performance-summary.txt` and "
        "`benchmark.json`. They can also be downloaded from the Benchmark page.")
    d.h2("CPU VM troubleshooting")
    d.table(["Symptom", "Cause", "Fix"], [
        ["`ssh: connect to host ... port 22: Connection timed out`",
         "NSG rule uses the wrong source IP, or VM stopped", "Check your IP (https://api.ipify.org), update the "
         "rule: `az network nsg rule update -g $RG --nsg-name nsg-cpu -n Allow-SSH-Instructor "
         "--source-address-prefixes <new-ip>/32`. Check the VM is running."],
        ["`Permission denied (publickey)`", "Wrong key or user", "Use `-i ~/.ssh/azure-ai-lab` and user `azureuser`."],
        ["`ModuleNotFoundError: No module named 'torch'` / 'flask'",
         "Virtual environment not active or install failed", "`source .venv/bin/activate` then "
         "`pip install -r requirements.txt`; or re-run `./install.sh`."],
        ["`pip` error: *No matching distribution found for torch==2.5.1+cpu*",
         "Python too new/old for the pinned wheels, or the extra index is blocked",
         "Use Ubuntu 22.04 (Python 3.10). Check outbound HTTPS to download.pytorch.org."],
        ["Browser: *This site can't be reached*", "Tunnel not running / app not started / port not allowed",
         "Keep the `ssh -L` terminal open; check the app terminal; `curl localhost:5000/health` on the VM. "
         "For Option B, check the NSG port 5000 rule."],
        ["`[Errno 98] Address already in use`", "Another copy of the app is running",
         "`tmux attach -t app` and stop it with Ctrl+C, or `pkill -f gunicorn`."],
        ["App starts then exits during model load", "No outbound Internet to download weights, or disk full",
         "Check `df -h`, check NSG outbound rules; re-run `./install.sh` (it pre-downloads the weights)."],
        ["Upload error *Upload too large*", "Request exceeds 120 MB / file exceeds 10 MB",
         "Upload fewer or smaller files; limits are in `config.py`."],
    ], widths=[4.6, 4.4, 7.4], font=8.8)

    # ------------------------------------------------------------------ GPU VM
    d.page_break()
    d.h1("5. GPU VM - step-by-step installation")
    d.table(["Setting", "Value"], [
        ["VM name", "vm-ai-gpu"],
        ["Size", "Standard_NC4as_T4_v3 - 4 vCPUs (AMD EPYC), 28 GB RAM, 1 x NVIDIA Tesla T4 (16 GB)"],
        ["Image", "Ubuntu Server 22.04 LTS (Gen2) - `Ubuntu2204`"],
        ["Security type", "Trusted Launch with Secure Boot disabled (simplifies NVIDIA driver installation)"],
        ["Network", "vnet-ai-lab / snet-gpu, Standard public IP, subnet NSG nsg-gpu"],
        ["OS disk", "128 GB (the CUDA build of PyTorch and its libraries need about 6 GB)"],
    ], widths=[4.0, 12.4])
    d.callout("danger", "GPU VMs are billed per minute while allocated and cost noticeably more than the CPU VM. "
                        "Create the GPU VM just before you need it and deallocate it as soon as the demonstration "
                        "is over (Section 7).")

    d.h2("Understanding the GPU software stack")
    d.figure("gpu-stack.png", 15)
    d.table(["Component", "What it is", "How it is installed here"], [
        ["NVIDIA driver", "Kernel module + user-space library (libcuda) that lets the OS talk to the GPU. "
         "`nvidia-smi` comes with it. Its 'CUDA Version' is the **newest** CUDA it supports, not an installed CUDA.",
         "`install-nvidia-driver.sh` (Ubuntu's signed data-centre driver packages) + reboot"],
        ["CUDA runtime", "Libraries an application uses at run time (libcudart, cuBLAS, cuDNN...). "
         "`torch.version.cuda` shows the version PyTorch was built with (12.1).",
         "Installed automatically by pip as dependencies of the CUDA PyTorch wheel"],
        ["CUDA Toolkit", "Developer kit: nvcc compiler, headers, profilers, samples - used to *build* CUDA software.",
         "**Not needed** for this lab"],
        ["PyTorch (CUDA build)", "Deep learning framework compiled against a specific CUDA version.",
         "`pip install -r requirements.txt` from https://download.pytorch.org/whl/cu121"],
    ], widths=[3.2, 8.0, 5.2], font=9)
    d.callout("warning", ["**Installing the CUDA Toolkit does not make PyTorch use the GPU.** A CPU-only PyTorch "
                          "build stays CPU-only no matter what is installed on the system. You need (1) a working "
                          "NVIDIA driver and (2) a PyTorch build compiled for CUDA.",
                          "**Compatibility rule:** the driver must be new enough for the CUDA runtime inside "
                          "PyTorch. CUDA 12.x builds need driver 525 or newer. Always pick the build from the "
                          "official selector at https://pytorch.org/get-started/locally/ (Linux · Pip · Python · "
                          "CUDA 12.x) - the command it shows uses the same index URL as our requirements.txt."])

    d.h2("Step G1 - Check GPU VM availability and quota")
    d.code("# Is the size offered in this region? (empty Restrictions column = available)\n"
           "az vm list-skus --location $LOCATION --size Standard_NC4as_T4_v3 --all --output table\n\n"
           "# How many NCASv3_T4 vCPUs may you use? (need at least 4 free)\n"
           "az vm list-usage --location $LOCATION --output table | grep -i \"NCASv3_T4\"")
    d.p("If the limit is 0, request an increase: Azure portal > **Quotas** > **Compute** > filter "
        "'NCASv3_T4' > select the region > **New quota request** (4 vCPUs). Approval can take from minutes to a "
        "few business days - request it well before the class. If the size is restricted, try another region "
        "(for example westeurope, westus2, southcentralus, centralindia) and use the same region for every step.")

    d.h2("Step G2 - Resource group, VNet, subnet and NSG")
    d.p("Already created in Section 3 (snet-gpu + nsg-gpu). If you are building only the GPU VM, run Steps N1-N3 first.")

    d.h2("Step G3 - Create the GPU VM")
    d.code("az vm create --resource-group $RG --name vm-ai-gpu \\\n"
           "  --image Ubuntu2204 --size Standard_NC4as_T4_v3 \\\n"
           "  --vnet-name $VNET --subnet snet-gpu --nsg \"\" --public-ip-sku Standard \\\n"
           "  --admin-username $ADMIN --ssh-key-values $SSH_KEY.pub \\\n"
           "  --os-disk-size-gb 128 \\\n"
           "  --security-type TrustedLaunch --enable-secure-boot false --enable-vtpm true \\\n"
           "  --output table\n\n"
           "GPU_IP=$(az vm show -d -g $RG -n vm-ai-gpu --query publicIps -o tsv)\n"
           "echo \"GPU VM public IP: $GPU_IP\"")
    d.h2("Step G4 - Connect using SSH")
    d.code("ssh -i $SSH_KEY $ADMIN@$GPU_IP\nlspci | grep -i nvidia      # the T4 must be listed as a PCI device")
    d.h2("Step G5 - Upload the GPU application and the gpu-images dataset (from the laptop)")
    d.code("ssh -i $SSH_KEY $ADMIN@$GPU_IP \"mkdir -p ~/azure-ai-image-classification/dataset\"\n"
           "scp -i $SSH_KEY -r gpu-vm $ADMIN@$GPU_IP:~/azure-ai-image-classification/\n"
           "scp -i $SSH_KEY -r dataset/gpu-images dataset/dataset-readme.csv \\\n"
           "    $ADMIN@$GPU_IP:~/azure-ai-image-classification/dataset/")
    d.h2("Step G6 - Install the NVIDIA driver and reboot")
    d.code("cd ~/azure-ai-image-classification/gpu-vm\nchmod +x *.sh\n./install-nvidia-driver.sh\nsudo reboot")
    d.p("The script runs `ubuntu-drivers list --gpgpu`, picks the newest data-centre (`-server`) branch offered for "
        "this kernel, installs it with `ubuntu-drivers install --gpgpu nvidia:<branch>-server` and adds "
        "`nvidia-utils-<branch>-server` (which provides `nvidia-smi`). Force a branch with "
        "`DRIVER_BRANCH=535 ./install-nvidia-driver.sh`.")
    d.callout("note", "Alternative: the Azure **NVIDIA GPU Driver Extension** installs the driver for you: "
                      "`az vm extension set -g $RG --vm-name vm-ai-gpu --name NvidiaGpuDriverLinux "
                      "--publisher Microsoft.HpcCompute`. Use one method, not both.")
    d.h2("Step G7 - Verify the driver and the GPU with nvidia-smi")
    d.code("ssh -i $SSH_KEY $ADMIN@$GPU_IP      # reconnect after the reboot (wait ~1 minute)\nnvidia-smi")
    d.p("You should see a table listing **Tesla T4**, about **15360MiB** of memory, the driver version and "
        "'CUDA Version'. No processes are running yet.")
    d.h2("Step G8 - Install Python, create the virtual environment, install CUDA-enabled PyTorch")
    d.code("cd ~/azure-ai-image-classification/gpu-vm\n./install.sh")
    d.p("`install.sh` checks `nvidia-smi` first and stops with a clear message if the driver is missing. It then "
        "installs python3/venv/pip, creates `.venv`, installs `torch==2.5.1+cu121` and `torchvision==0.20.1+cu121` "
        "from the official PyTorch index plus Flask and the other requirements, downloads the ResNet-50 weights "
        "and runs `verify_environment.py`. Manual equivalent:")
    d.code("sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip\n"
           "python3 -m venv .venv && source .venv/bin/activate\n"
           "python -m pip install --upgrade pip wheel\n"
           "pip install -r requirements.txt       # CUDA 12.1 build of PyTorch (~3 GB download)")
    d.h2("Step G9 - Verify torch.cuda.is_available() and the GPU from Python")
    d.code("source .venv/bin/activate\n"
           "python -c \"import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())\"\n"
           "# expected: 2.5.1+cu121 12.1 True\n"
           "python -c \"import torch; print(torch.cuda.get_device_name(0)); "
           "print(round(torch.cuda.get_device_properties(0).total_memory/2**30,1), 'GB')\"\n"
           "# expected: Tesla T4 / 14.6 GB\n"
           "python verify_environment.py          # must end with READY")
    d.h2("Step G10 - Start the application")
    d.code("tmux new -s app\n./run.sh\n# look for: [startup] Model loaded in ...s on cuda:0")
    d.p("The banner at the top of every page shows **Mode: GPU (CUDA)**, the GPU name and the model device "
        "`cuda:0`. If CUDA is not available the app shows a red **DEVICE ERROR** and refuses to classify - it "
        "never silently falls back to the CPU.")
    d.h2("Step G11 - Open the application")
    d.code("# laptop: use local port 5001 so the CPU tunnel can stay on 5000\n"
           "ssh -i $SSH_KEY -N -L 5001:localhost:5000 $ADMIN@$GPU_IP\n# browse to http://localhost:5001")
    d.h2("Step G12 - Verify GPU utilisation during classification")
    d.code("# second SSH session on the GPU VM\nwatch -n 1 nvidia-smi\n"
           "# or a compact view:\nnvidia-smi --query-gpu=utilization.gpu,memory.used,power.draw --format=csv -l 1")
    d.p("Upload the 100 images (or start a benchmark). GPU utilisation rises and a `python`/`gunicorn` process "
        "appears in the process list using GPU memory. The app's **System** page shows the same live values.")
    d.h2("Step G13 - Run the 100-image benchmark and generate the performance report")
    d.code("cd ~/azure-ai-image-classification/gpu-vm\n./run.sh benchmark\n"
           "cat results/benchmarks/*_cuda/performance-summary.txt")

    d.h2("Step G14 - Build the CPU vs GPU comparison chart")
    d.code("# laptop: copy the CPU VM's latest benchmark CSV to the GPU VM\n"
           "CPU_RUN=$(ssh -i $SSH_KEY $ADMIN@$CPU_IP 'ls -td ~/azure-ai-image-classification/cpu-vm/results/benchmarks/*/ | head -1')\n"
           "scp -i $SSH_KEY \"$ADMIN@$CPU_IP:${CPU_RUN}benchmark-results.csv\" cpu-benchmark-results.csv\n"
           "scp -i $SSH_KEY cpu-benchmark-results.csv $ADMIN@$GPU_IP:~/\n\n"
           "# GPU VM:\ncd ~/azure-ai-image-classification/gpu-vm && source .venv/bin/activate\n"
           "GPU_RUN=$(ls -td results/benchmarks/*_cuda/ | head -1)\n"
           "python compare.py --cpu ~/cpu-benchmark-results.csv --gpu ${GPU_RUN}benchmark-results.csv --output ~/comparison\n\n"
           "# laptop: download the chart and summary\nscp -i $SSH_KEY -r $ADMIN@$GPU_IP:~/comparison .")
    d.p("`compare.py` refuses to compare files that were not produced on a CPU VM and a GPU VM respectively, and "
        "prints fairness checks (same weights SHA-256, same dataset fingerprint, same precision, same number of images).")

    d.h2("GPU VM troubleshooting")
    d.table(["Symptom", "Likely cause", "Fix"], [
        ["`nvidia-smi: command not found`", "Driver (utils) not installed",
         "Run `./install-nvidia-driver.sh`, then `sudo reboot`."],
        ["`NVIDIA-SMI has failed because it couldn't communicate with the NVIDIA driver`",
         "Driver installed but not loaded: no reboot yet, kernel updated, or Secure Boot blocked the module",
         "`sudo reboot`. Check `mokutil --sb-state` (should be disabled - Step G3) and `dmesg | grep -i nvidia`. "
         "Reinstall: `sudo apt-get install --reinstall nvidia-driver-<branch>-server` or use the Azure driver extension."],
        ["`lspci` shows no NVIDIA device", "Not a GPU VM size", "Check `az vm show -g $RG -n vm-ai-gpu --query hardwareProfile`."],
        ["`torch.cuda.is_available()` is False, `torch.version.cuda` is None",
         "CPU-only PyTorch installed (e.g. plain `pip install torch` from another guide)",
         "`pip uninstall -y torch torchvision && pip install -r requirements.txt` in the gpu-vm folder."],
        ["`torch.cuda.is_available()` is False, `torch.version.cuda` is 12.1",
         "Driver missing/too old for CUDA 12.x, or VM not rebooted",
         "Check `nvidia-smi`; driver must be 525+. Install a newer `-server` branch and reboot."],
        ["`CUDA driver version is insufficient for CUDA runtime version`", "Driver older than the PyTorch CUDA build",
         "Upgrade the driver (Step G6 with a newer DRIVER_BRANCH) or install a PyTorch build for an older CUDA."],
        ["`CUDA out of memory`", "Batch too large or another process uses the GPU",
         "Use a smaller batch size; check `nvidia-smi` for other processes; restart the app."],
        ["App shows red *DEVICE ERROR*", "The model could not be put on the GPU (message explains why)",
         "Fix the cause shown, then `./run.sh`. The app never falls back to CPU by design."],
        ["Model loading error / `HTTP Error 403` / timeout", "No outbound HTTPS to download.pytorch.org",
         "Check NSG outbound rules and DNS; re-run `./install.sh` which pre-downloads the weights."],
        ["`QuotaExceeded` / `SkuNotAvailable` when creating the VM", "No GPU quota or capacity in the region",
         "Step G1: request quota, or choose another region (recreate the RG there)."],
    ], widths=[4.6, 4.6, 7.2], font=8.6)

    # ---------------------------------------------------------- cleanup
    d.page_break()
    d.h1("6. Fairness checklist before comparing")
    d.bullets([
        "Same application code: only `config.py`, `requirements.txt` and `install.sh` differ "
        "(`diff -r cpu-vm gpu-vm` on the laptop shows this).",
        "Same model and weights: compare *Weights SHA-256* on both System pages - they must be identical.",
        "Same dataset: compare the *dataset fingerprint* in both performance summaries.",
        "Same batch sizes, same repetitions (>= 3, median reported), same warm-up, same FP32 precision.",
        "Nothing else running: do not run a benchmark while someone is uploading images to the same VM.",
        "Record the VM sizes. Note that the GPU VM has 4 vCPUs and the CPU VM has 8: preprocessing (CPU work) "
        "may be slower on the GPU VM. The *inference* columns isolate the device itself.",
    ])

    d.h1("7. Cleanup and cost control")
    d.p("See the CPU-GPU-Comparison-Lab document (Cleanup section) for the full explanation. The essential commands:")
    d.code("# stop the app: in the tmux window press Ctrl+C (or: tmux kill-session -t app)\n\n"
           "# deallocate both VMs (stops compute billing)\n"
           "az vm deallocate --resource-group $RG --name vm-ai-gpu\n"
           "az vm deallocate --resource-group $RG --name vm-ai-cpu\n"
           "az vm list -d -g $RG --query \"[].{name:name, state:powerState}\" -o table   # 'VM deallocated'\n\n"
           "# after the class: delete EVERYTHING\n"
           "az group delete --name $RG --yes --no-wait\n"
           "az group exists --name $RG          # 'false' when deletion has finished")
    d.save(path)
