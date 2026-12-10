"""Azure-Portal-VM-Setup.docx - create the CPU VM and the GPU VM with the Azure portal (no Azure CLI)."""
from docx_helpers import Doc


def build(path):
    d = Doc("Azure Portal VM Setup Guide",
            "Create the CPU VM and the GPU VM in the Azure portal for the Azure AI Image Classification - "
            "CPU vs GPU practical",
            ["Audience: instructor and students who prefer the Azure portal to the Azure CLI.",
             "Platform: Azure portal (https://portal.azure.com) · Ubuntu 22.04 LTS · SSH from the laptop.",
             "Companion to Azure-VM-Setup.docx (same names, same values, CLI version)."],
            "Azure Portal VM Setup Guide · Azure AI Image Classification - CPU vs GPU Lab")

    # ------------------------------------------------------------ 1. overview
    d.h1("1. What you will build")
    d.p("You will use the Azure portal to create the same lab environment that `Azure-VM-Setup.docx` creates "
        "with the Azure CLI: one resource group, one virtual network with two subnets, two network security "
        "groups and two Ubuntu virtual machines. Use exactly these names. The other lab documents, the README "
        "and the cleanup steps all expect them.")
    d.table(["Resource", "Name", "Key settings"], [
        ["Resource group", "rg-ai-cpu-gpu-lab", "Region **East US** (or any region where you have GPU quota)"],
        ["SSH key", "azure-ai-lab-key", "One key pair for both VMs, stored in the resource group"],
        ["Network security group", "nsg-cpu, nsg-gpu", "Inbound: SSH (22) from **your IP only**"],
        ["Virtual network", "vnet-ai-lab", "Address space 10.50.0.0/16"],
        ["Subnet", "snet-cpu · snet-gpu", "10.50.1.0/24 (nsg-cpu) · 10.50.2.0/24 (nsg-gpu)"],
        ["CPU VM", "vm-ai-cpu", "Standard_D8as_v5 (8 vCPU, 32 GB), Ubuntu 22.04, 64 GiB disk"],
        ["GPU VM", "vm-ai-gpu", "Standard_NC4as_T4_v3 (4 vCPU, 28 GB, NVIDIA T4), Ubuntu 22.04, 128 GiB disk, "
                               "Secure Boot **off**"],
    ], widths=[3.6, 4.0, 8.8])
    d.callout("lab", "Build order: **quota check > resource group > SSH key > NSGs > virtual network > CPU VM > "
                     "GPU VM**. The NSGs come before the virtual network so you can attach them to the subnets while "
                     "you create the network.")
    d.callout("note", "Azure renames buttons and moves fields between tabs from time to time. If a label in this "
                      "guide does not match your screen exactly, look for the field with the same meaning on the "
                      "same tab. The **values** in the tables are what matter.")

    # ------------------------------------------------------------ 2. prerequisites
    d.h1("2. Before you start")
    d.h2("What you need")
    d.bullets([
        "An Azure account that can create resources in a subscription, and a modern browser.",
        "An **SSH client** on the laptop: built into Windows 10/11 (PowerShell or Git Bash), macOS and Linux.",
        "The project folder `azure-ai-image-classification/` on the laptop. You copy `cpu-vm/`, `gpu-vm/` and "
        "`dataset/` to the VMs with `scp` (the portal cannot upload folders to a VM).",
        "Your laptop's **public IP address**. Open https://api.ipify.org in the browser and note it. The portal "
        "can also fill it in for you (the *My IP address* option).",
    ])
    d.h2("Step P0 - Choose the right subscription")
    d.p("Quota is set **per subscription and per region**. If your account has several subscriptions, they can "
        "have very different GPU limits. When we tested this lab, one subscription had 0 NCASv3_T4 vCPUs and "
        "another had 8 in the same region. Pick the subscription first and use it for every step.")
    d.numbered([
        "In the portal, open **Subscriptions** (type it in the search bar at the top).",
        "Note the name of the subscription you will use. Every *Create* page below has a **Subscription** "
        "drop-down: always select this one.",
    ])

    # ------------------------------------------------------------ 3. quota
    d.h1("3. Step P1 - Check the vCPU quota")
    d.p("Check quota **before** class. A GPU quota request can take from minutes to a few business days.")
    d.numbered([
        "Search for **Quotas** and open it. Select **Compute**.",
        "Set the filters: **Subscription** = your lab subscription, **Region** = East US.",
        "Type each name below in the search box and compare *Usage* with *Limit*:",
    ])
    d.table(["Quota name", "Needed", "Why"], [
        ["Standard NCASv3_T4 Family vCPUs", "4", "The GPU VM (Standard_NC4as_T4_v3)"],
        ["Standard DASv5 Family vCPUs", "8", "The CPU VM (Standard_D8as_v5)"],
        ["Total Regional vCPUs", "12", "Both VMs together (8 + 4)"],
    ], widths=[6.0, 2.0, 8.4])
    d.p("If a limit is too low, select the row and click the **pencil (edit) icon** or **New quota request**, "
        "enter the new limit and submit. A small request is often approved automatically. Otherwise it creates "
        "a support request.")
    d.callout("tip", ["**CPU VM fallback:** if the DASv5 limit is 0 but another 8-vCPU family has quota, use that "
                      "size instead. **Standard_D8as_v4** (DASv4 family) has the same 8 vCPUs and 32 GB RAM and was "
                      "used successfully in testing. Standard_D8s_v5 also works. Record which size you used.",
                      "**GPU VM:** there is no equivalent fallback. The old *NC* and *NV* family quotas that "
                      "some subscriptions show belong to retired sizes, and *NVSv4* uses AMD GPUs without "
                      "CUDA. You need NCASv3_T4 quota."])

    # ------------------------------------------------------------ 4. RG + key
    d.h1("4. Resource group and SSH key")
    d.h2("Step P2 - Create the resource group")
    d.numbered([
        "Search for **Resource groups** > **+ Create**.",
        "Subscription: your lab subscription. Resource group: `rg-ai-cpu-gpu-lab`. Region: **(US) East US**.",
        "**Review + create** > **Create**.",
    ])
    d.h2("Step P3 - Create one SSH key pair for both VMs")
    d.p("Both VMs use key-based SSH login (no passwords). Choose **one** of these options:")
    d.h3("Option A - Let Azure generate the key (simplest)")
    d.numbered([
        "Search for **SSH keys** > **+ Create**.",
        "Resource group: `rg-ai-cpu-gpu-lab`, Region: East US, Key pair name: `azure-ai-lab-key`, "
        "SSH public key source: **Generate new key pair**.",
        "**Review + create** > **Create**. The portal shows *Generate new key pair*: click "
        "**Download private key and create resource**.",
        "Move the downloaded `azure-ai-lab-key.pem` into the `.ssh` folder in your home folder "
        "(`C:\\Users\\<you>\\.ssh\\` on Windows, `~/.ssh/` on macOS/Linux).",
        "Restrict the file's permissions, otherwise `ssh` refuses to use it (*UNPROTECTED PRIVATE KEY FILE*):",
    ])
    d.code("# macOS / Linux / Git Bash\nchmod 400 ~/.ssh/azure-ai-lab-key.pem\n\n"
           "# Windows PowerShell\nicacls \"$env:USERPROFILE\\.ssh\\azure-ai-lab-key.pem\" /inheritance:r /grant:r \"$($env:USERNAME):R\"")
    d.callout("warning", "The private key can be downloaded **only once**. Keep it safe and never share it in chat "
                         "or e-mail. If you lose it, use the VM's *Help > Reset password* blade to add a new key.")
    d.h3("Option B - Use a key you already have")
    d.p("If you already created `~/.ssh/azure-ai-lab` with `ssh-keygen` (CLI guide), skip the SSH key resource. "
        "When you create each VM, choose SSH public key source **Use existing public key** and paste the contents "
        "of `~/.ssh/azure-ai-lab.pub`. In the SSH commands below, use `-i ~/.ssh/azure-ai-lab` in place of "
        "`-i ~/.ssh/azure-ai-lab-key.pem`.")

    # ------------------------------------------------------------ 5. network
    d.h1("5. Network security groups and virtual network")
    d.h2("Step P4 - Create the two network security groups")
    d.p("Repeat these steps twice: once for `nsg-cpu` and once for `nsg-gpu`.")
    d.numbered([
        "Search for **Network security groups** > **+ Create**.",
        "Resource group: `rg-ai-cpu-gpu-lab`, Name: `nsg-cpu` (then `nsg-gpu`), Region: East US.",
        "**Review + create** > **Create** > **Go to resource**.",
        "In the left menu open **Settings > Inbound security rules** > **+ Add**, and fill in:",
    ])
    d.table(["Field", "Value"], [
        ["Source", "**My IP address** (the portal fills in your current public IP). Or choose *IP Addresses* "
                   "and type `<your-ip>/32`."],
        ["Source port ranges", "*"],
        ["Destination", "Any"],
        ["Service", "**SSH** (sets TCP, port 22)"],
        ["Action", "Allow"],
        ["Priority", "100"],
        ["Name", "`Allow-SSH-Instructor`"],
    ], widths=[4.0, 12.4])
    d.p("Click **Add**. The default rules stay in place: `DenyAllInBound` blocks everything else from the "
        "Internet, and `AllowInternetOutBound` lets the VM download packages.")
    d.callout("danger", "Never set the SSH source to *Any*, and do not open port 5000 to the Internet. The lab web "
                        "application has no login. You open it through an SSH tunnel (Section 8).")

    d.h2("Step P5 - Create the virtual network with both subnets")
    d.numbered([
        "Search for **Virtual networks** > **+ Create**.",
        "**Basics** tab: Resource group `rg-ai-cpu-gpu-lab`, Name `vnet-ai-lab`, Region East US.",
        "**Security** tab: leave Azure Bastion, Azure Firewall and DDoS Network Protection **off** "
        "(they cost extra and this lab does not need them).",
        "**IP addresses** tab: set the IPv4 address space to `10.50.0.0/16`. If a `default` subnet is listed, "
        "delete it (trash icon).",
        "Click **+ Add a subnet** and create the CPU subnet. Then click **+ Add a subnet** again for the GPU "
        "subnet:",
    ])
    d.table(["Field", "CPU subnet", "GPU subnet"], [
        ["Name", "`snet-cpu`", "`snet-gpu`"],
        ["Starting address / Size", "10.50.1.0 · /24", "10.50.2.0 · /24"],
        ["Network security group", "**nsg-cpu**", "**nsg-gpu**"],
        ["Private subnet (no default outbound access)", "Leave **unchecked**", "Leave **unchecked**"],
    ], widths=[6.0, 5.2, 5.2])
    d.numbered(["**Review + create** > **Create**."])
    d.p("Check: open **vnet-ai-lab > Settings > Subnets**. Both subnets should be listed, each showing its NSG. "
        "If the NSG column is empty, click the subnet, choose the NSG and **Save**.")

    # ------------------------------------------------------------ 6. CPU VM
    d.page_break()
    d.h1("6. Step P6 - Create the CPU VM")
    d.p("Search for **Virtual machines** > **+ Create** > **Azure virtual machine**. Fill in each tab as shown, "
        "then click **Next** to move to the next tab.")
    d.h2("Basics tab")
    d.table(["Field", "Value"], [
        ["Subscription / Resource group", "Your lab subscription / `rg-ai-cpu-gpu-lab`"],
        ["Virtual machine name", "`vm-ai-cpu`"],
        ["Region", "(US) East US"],
        ["Availability options", "No infrastructure redundancy required"],
        ["Security type", "Trusted launch virtual machines (default)"],
        ["Image", "**Ubuntu Server 22.04 LTS - x64 Gen2**"],
        ["VM architecture", "x64"],
        ["Run with Azure Spot discount", "Unchecked (Spot VMs can be evicted in the middle of the lab)"],
        ["Size", "**See all sizes** > search `D8as_v5` > select **Standard_D8as_v5** > Select. "
                 "Fallback: `Standard_D8as_v4` (Step P1)."],
        ["Authentication type", "SSH public key"],
        ["Username", "`azureuser`"],
        ["SSH public key source", "**Use existing key stored in Azure** > `azure-ai-lab-key` "
                                  "(Option B: *Use existing public key* and paste the .pub file)"],
        ["Public inbound ports", "**None** (the subnet NSG already allows SSH from your IP)"],
    ], widths=[5.0, 11.4])
    d.h2("Disks tab")
    d.table(["Field", "Value"], [
        ["OS disk size", "**64 GiB**"],
        ["OS disk type", "Standard SSD or Premium SSD"],
        ["Delete with VM", "Checked"],
    ], widths=[5.0, 11.4])
    d.h2("Networking tab")
    d.table(["Field", "Value"], [
        ["Virtual network", "`vnet-ai-lab`"],
        ["Subnet", "**snet-cpu (10.50.1.0/24)**"],
        ["Public IP", "(new) vm-ai-cpu-ip (Standard SKU)"],
        ["NIC network security group", "**None**. The subnet NSG `nsg-cpu` protects the VM, and a second NSG on "
                                       "the network card would only add another place to update rules."],
        ["Delete public IP and NIC when VM is deleted", "Checked"],
        ["Load balancing", "None"],
    ], widths=[5.0, 11.4])
    d.h2("Management tab")
    d.table(["Field", "Value"], [
        ["Enable auto-shutdown", "**On**, as a cost safety net. Pick a time after your class ends and your "
                                 "time zone."],
        ["Notification before shutdown", "Optional (enter your e-mail)"],
        ["Everything else", "Leave the defaults"],
    ], widths=[5.0, 11.4])
    d.p("**Monitoring**, **Advanced** and **Tags** tabs: leave the defaults. Optionally add the tag "
        "`lab = cpu-vs-gpu` on the Tags tab.")
    d.h2("Review + create")
    d.numbered([
        "Wait for **Validation passed**. Check the price per hour shown at the top.",
        "Click **Create**. Deployment takes 1-3 minutes. Then click **Go to resource**.",
        "On the **Overview** page, copy the **Public IP address**. This guide calls it `<CPU_IP>`.",
    ])

    # ------------------------------------------------------------ 7. GPU VM
    d.page_break()
    d.h1("7. Step P7 - Create the GPU VM")
    d.callout("danger", "GPU VMs cost much more per hour than the CPU VM. Create the GPU VM shortly before you "
                        "need it, and stop or delete it as soon as the demonstration is over (Section 10).")
    d.p("Search for **Virtual machines** > **+ Create** > **Azure virtual machine**. The tabs are the same as for "
        "the CPU VM. Only the values marked **bold** below differ.")
    d.h2("Basics tab")
    d.table(["Field", "Value"], [
        ["Subscription / Resource group", "Your lab subscription (the one with NCASv3_T4 quota) / `rg-ai-cpu-gpu-lab`"],
        ["Virtual machine name", "**vm-ai-gpu**"],
        ["Region", "(US) East US"],
        ["Availability options", "No infrastructure redundancy required"],
        ["Security type", "Trusted launch virtual machines, then click **Configure security features**: "
                          "**uncheck Enable secure boot**, keep *Enable vTPM* checked."],
        ["Image", "Ubuntu Server 22.04 LTS - x64 Gen2"],
        ["Run with Azure Spot discount", "Unchecked"],
        ["Size", "**See all sizes** > search **NC4as_T4** > select **Standard_NC4as_T4_v3** > Select"],
        ["Authentication / Username / Key", "SSH public key / `azureuser` / `azure-ai-lab-key` (same as the CPU VM)"],
        ["Public inbound ports", "None"],
    ], widths=[5.0, 11.4])
    d.callout("warning", ["**Why Secure Boot must be off:** with Secure Boot on, Linux refuses to load the NVIDIA "
                          "kernel module, and `nvidia-smi` fails even though the driver is installed.",
                          "**If the size is greyed out** or validation reports a *quota* error, the selected "
                          "subscription has no NCASv3_T4 quota in this region (Step P0 and Step P1)."])
    d.h2("Disks, Networking and Management tabs")
    d.table(["Tab", "Field", "Value"], [
        ["Disks", "OS disk size", "**128 GiB** (CUDA PyTorch and its libraries need several GB)"],
        ["Networking", "Virtual network / Subnet", "`vnet-ai-lab` / **snet-gpu (10.50.2.0/24)**"],
        ["Networking", "Public IP", "(new) vm-ai-gpu-ip"],
        ["Networking", "NIC network security group", "None"],
        ["Networking", "Delete public IP and NIC when VM is deleted", "Checked"],
        ["Management", "Enable auto-shutdown", "**On**. Strongly recommended for the GPU VM."],
    ], widths=[2.8, 5.4, 8.2])
    d.numbered([
        "**Review + create** > wait for *Validation passed* > **Create**.",
        "**Go to resource** > copy the **Public IP address**. This guide calls it `<GPU_IP>`.",
    ])
    d.p("Optional check without SSH: on the VM page open **Operations > Run command > RunShellScript**, run "
        "`lspci | grep -i nvidia` and click **Run**. The output must list a *Tesla T4*.")

    # ------------------------------------------------------------ 8. software
    d.h1("8. Install and run the application (terminal on the laptop)")
    d.p("The portal creates the VMs. You install the software over SSH, using the same steps as the CLI guide. "
        "Open **Git Bash** (Windows) or a terminal (macOS/Linux) **inside the azure-ai-image-classification "
        "folder**, and set these variables in every new terminal:")
    d.code("KEY=~/.ssh/azure-ai-lab-key.pem      # Option B: KEY=~/.ssh/azure-ai-lab\n"
           "CPU_IP=<paste the CPU VM public IP>\n"
           "GPU_IP=<paste the GPU VM public IP>")
    d.p("Tip: on each VM's page, the portal's **Connect** button shows the exact `ssh` command for that VM.")

    d.h2("Step P8 - CPU VM: upload, install, start")
    d.code("# laptop: copy the CPU app and the cpu-images dataset\n"
           "ssh -i $KEY -o StrictHostKeyChecking=accept-new azureuser@$CPU_IP \"mkdir -p ~/azure-ai-image-classification/dataset\"\n"
           "scp -i $KEY -r cpu-vm azureuser@$CPU_IP:~/azure-ai-image-classification/\n"
           "scp -i $KEY -r dataset/cpu-images dataset/dataset-readme.csv azureuser@$CPU_IP:~/azure-ai-image-classification/dataset/\n\n"
           "# log in to the CPU VM\nssh -i $KEY azureuser@$CPU_IP\n"
           "cd ~/azure-ai-image-classification/cpu-vm && chmod +x *.sh\n"
           "./install.sh            # about 5 minutes; must end with READY\n"
           "tmux new -s app         # inside tmux:\n"
           "./run.sh                # wait for 'Listening at: http://0.0.0.0:5000', then Ctrl+B, D to detach")

    d.h2("Step P9 - GPU VM: upload, NVIDIA driver, reboot, install, start")
    d.code("# laptop: copy the GPU app and the gpu-images dataset\n"
           "ssh -i $KEY -o StrictHostKeyChecking=accept-new azureuser@$GPU_IP \"mkdir -p ~/azure-ai-image-classification/dataset\"\n"
           "scp -i $KEY -r gpu-vm azureuser@$GPU_IP:~/azure-ai-image-classification/\n"
           "scp -i $KEY -r dataset/gpu-images dataset/dataset-readme.csv azureuser@$GPU_IP:~/azure-ai-image-classification/dataset/\n\n"
           "# log in to the GPU VM and install the NVIDIA driver\nssh -i $KEY azureuser@$GPU_IP\n"
           "cd ~/azure-ai-image-classification/gpu-vm && chmod +x *.sh\n"
           "DRIVER_BRANCH=580 ./install-nvidia-driver.sh")
    d.callout("warning", ["**Use DRIVER_BRANCH=580.** Without it, the script picks the newest data-centre "
                          "driver branch. In December 2026 that was **620**, and Ubuntu had no ready-made 620 "
                          "kernel module for the Azure kernel. The script finished without errors, but after the "
                          "reboot `nvidia-smi` reported *couldn't communicate with the NVIDIA driver*. Branch 580 "
                          "worked: driver 580.196.07, and PyTorch's CUDA 12.1 build ran on it.",
                          "Already ran the script without the variable? Remove the broken driver with "
                          "`sudo apt-get purge -y \"*nvidia*620*\"`, then run "
                          "`DRIVER_BRANCH=580 ./install-nvidia-driver.sh`."])
    d.p("**Reboot from the portal:** open **vm-ai-gpu > Overview > Restart** (or run `sudo reboot` in SSH). Wait "
        "about a minute, then reconnect:")
    d.code("ssh -i $KEY azureuser@$GPU_IP\n"
           "nvidia-smi              # must show 'Tesla T4' and the driver version\n"
           "cd ~/azure-ai-image-classification/gpu-vm\n"
           "./install.sh            # must show torch.cuda.is_available(): True and end with READY\n"
           "tmux new -s app         # inside tmux:\n"
           "./run.sh                # look for 'Model loaded ... on cuda:0', then Ctrl+B, D")

    d.h2("Step P10 - Open both applications in the browser")
    d.p("Open two **new** laptop terminals and leave them running. Each one is a secure SSH tunnel to one VM's "
        "web application:")
    d.code("ssh -i ~/.ssh/azure-ai-lab-key.pem -N -L 5000:localhost:5000 azureuser@<CPU_IP>   # then open http://localhost:5000\n"
           "ssh -i ~/.ssh/azure-ai-lab-key.pem -N -L 5001:localhost:5000 azureuser@<GPU_IP>   # then open http://localhost:5001")
    d.p("The CPU application has a blue banner and the GPU application a green one. Upload images on the "
        "**Classify** page, check the timings on the results page, and run the **Benchmark** page on both VMs. "
        "For the comparison chart and the full classroom procedure, follow `CPU-GPU-Comparison-Lab.docx` and "
        "Step G14 of `Azure-VM-Setup.docx`.")

    # ------------------------------------------------------------ 9. portal tasks
    d.h1("9. Useful portal tasks during the lab")
    d.table(["Task", "Where in the portal"], [
        ["Your public IP changed (SSH times out)", "**nsg-cpu** / **nsg-gpu > Inbound security rules > "
         "Allow-SSH-Instructor** > Source: *My IP address* > **Save**"],
        ["Run a command without SSH", "VM > **Operations > Run command > RunShellScript**, e.g. `nvidia-smi`, "
         "`tmux ls`, `df -h`"],
        ["Console when SSH is broken", "VM > **Help > Serial console**"],
        ["See CPU usage during a benchmark", "VM > **Monitoring > Metrics** > *Percentage CPU*"],
        ["Change or turn off auto-shutdown", "VM > **Operations > Auto-shutdown**"],
        ["Check what the lab costs", "**Cost Management > Cost analysis**, scope `rg-ai-cpu-gpu-lab`"],
        ["Let a student reach a VM", "Add their IP as another source in *Allow-SSH-Instructor*, or add their public "
         "key in VM > **Help > Reset password** (mode *Reset SSH public key*)"],
    ], widths=[5.0, 11.4], font=9)

    # ------------------------------------------------------------ 10. cleanup
    d.h1("10. Stop and clean up")
    d.h2("Stop the VMs (end of a session)")
    d.numbered([
        "Open **Virtual machines**, tick `vm-ai-gpu` and `vm-ai-cpu`, then click **Stop**.",
        "Wait until **Status** shows **Stopped (deallocated)**. Compute billing stops at this point. Disks and "
        "public IPs still cost a little.",
    ])
    d.callout("warning", "Running `sudo shutdown` inside Ubuntu leaves the VM **Stopped** but still **allocated**, "
                         "so it is still billed. Always stop VMs with the portal's **Stop** button.")
    d.h2("Delete everything (after the class)")
    d.numbered([
        "Open **Resource groups > rg-ai-cpu-gpu-lab > Delete resource group**.",
        "Type `rg-ai-cpu-gpu-lab` to confirm, then click **Delete**. The VMs, disks, NICs, public IPs, NSGs, the "
        "virtual network and the SSH key resource are all removed.",
        "After a few minutes, refresh **Resource groups** and check that `rg-ai-cpu-gpu-lab` is gone.",
        "Delete the local private key file if you no longer need it.",
    ])

    # ------------------------------------------------------------ 11. troubleshooting
    d.h1("11. Troubleshooting (portal-specific)")
    d.table(["Symptom", "Cause", "Fix"], [
        ["Size list shows Standard_NC4as_T4_v3 as unavailable, or a *quota exceeded* error",
         "No NCASv3_T4 quota in this subscription and region",
         "Step P0 (other subscription) and Step P1 (quota request), or another region with quota"],
        ["*SkuNotAvailable* / *capacity* error", "The region has no free capacity for that size right now",
         "Try again later or use another region. Create **all** lab resources in that region."],
        ["SSH: *Connection timed out*", "Your IP changed, NSG not attached to the subnet, or VM stopped",
         "Update the NSG rule (Section 9). Check *vnet-ai-lab > Subnets*. Check the VM status is *Running*."],
        ["SSH: *UNPROTECTED PRIVATE KEY FILE* / *Permission denied (publickey)*",
         "The .pem file permissions are too open, or the wrong key/user is used",
         "Step P3 permission command. Use `-i` with the right key and user `azureuser`."],
        ["`nvidia-smi`: *couldn't communicate with the NVIDIA driver* after reboot",
         "No kernel module for the chosen driver branch, or Secure Boot is on",
         "Step P9 warning (use branch 580). VM > *Configuration*: Secure Boot must be disabled."],
        ["GPU app shows a red DEVICE ERROR", "CUDA is not usable (driver missing, or CPU-only PyTorch installed)",
         "Fix `nvidia-smi` first, then re-run `./install.sh` in the `gpu-vm` folder"],
        ["Browser: *This site can't be reached* on localhost:5000/5001",
         "Tunnel terminal closed, or the app is not running", "Restart the `ssh -L` tunnel. On the VM: "
         "`tmux attach -t app`."],
    ], widths=[4.8, 4.6, 7.0], font=8.6)

    # ------------------------------------------------------------ 12. tested
    d.h1("12. Tested configuration (December 2026)")
    d.p("These settings were used for a full end-to-end test in East US. All the web pages, single and "
        "100-image uploads, rejection of invalid files, CSV downloads, history and the browser and command-line "
        "benchmarks worked on both VMs.")
    d.table(["", "CPU VM", "GPU VM"], [
        ["Size", "Standard_D8as_v4 (DASv5 had no quota)", "Standard_NC4as_T4_v3, Tesla T4 16 GB"],
        ["Image / security", "Ubuntu 22.04 Gen2", "Ubuntu 22.04 Gen2, Trusted launch, Secure Boot off"],
        ["Driver / PyTorch", "torch 2.5.1+cpu", "NVIDIA 580.196.07 / torch 2.5.1+cu121"],
        ["Best throughput (100 images)", "25 images/s (batch 8)", "306 images/s (batch 32)"],
        ["Top-1 / top-5 correct", "95 / 99 of 100", "95 / 99 of 100 (identical predictions)"],
    ], widths=[4.4, 5.6, 6.4], font=9)
    d.p("Measured GPU speed-up: **5.8x** at batch size 1, rising to **17.6x** at batch size 32 end-to-end "
        "(**25x** for model inference alone). Your numbers will differ slightly. Always use your own "
        "measurements for the lab worksheet.")
    d.save(path)
