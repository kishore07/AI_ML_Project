"""CPU-GPU-Comparison-Lab.docx - practical lab, instructor guide, worksheets and cleanup."""
from docx_helpers import Doc


def build(path):
    d = Doc("CPU vs GPU Comparison Lab",
            "Practical lab, instructor demonstration guide, results worksheet and cleanup",
            ["Audience: instructor (demonstration guide) and students (worksheet and questions).",
             "Prerequisite: both VMs prepared with the Azure-VM-Setup guide."],
            "CPU vs GPU Comparison Lab · Azure AI Image Classification")

    d.h1("1. Lab overview")
    d.p("**Goal:** show, with real measurements, why AI workloads are commonly run on GPU virtual machines instead "
        "of CPU-only virtual machines.")
    d.p("**What happens:** the same 100 photographs are classified by the same pretrained ResNet-50 model, with "
        "the same code and settings, on an Azure CPU VM and an Azure GPU VM. Students watch the browser application "
        "on both machines and compare the measured times.")
    d.table(["Item", "CPU VM", "GPU VM"], [
        ["Azure size", "Standard_D8as_v5", "Standard_NC4as_T4_v3"],
        ["Processor used by the model", "8 vCPUs (AMD EPYC)", "NVIDIA Tesla T4 (2,560 CUDA cores, 16 GB)"],
        ["PyTorch build / device", "2.5.1+cpu · device = cpu", "2.5.1+cu121 · device = cuda"],
        ["Model / weights", "ResNet-50 · IMAGENET1K_V2", "ResNet-50 · IMAGENET1K_V2 (identical file)"],
        ["Dataset", "dataset/cpu-images (100 images)", "dataset/gpu-images (same 100 images)"],
        ["Application", "cpu-vm/ (Flask)", "gpu-vm/ (identical code, config.py differs)"],
        ["URL used in class", "http://localhost:5000 (SSH tunnel)", "http://localhost:5001 (SSH tunnel)"],
    ], widths=[4.6, 5.9, 5.9])
    d.figure("architecture.png", 15.5, "Lab architecture - see Azure-VM-Setup.docx for every build step")
    d.h2("Learning outcomes")
    d.bullets(["Explain AI, computer vision, image classification, pretrained models and inference.",
               "Describe CPU and GPU architecture and why parallel processing suits neural networks.",
               "Deploy an AI application on Azure Ubuntu VMs inside a VNet with NSG-restricted access.",
               "Install and verify an NVIDIA driver and CUDA-enabled PyTorch.",
               "Measure latency, throughput and utilisation fairly, and interpret the results critically."])

    # ------------------------------------------------------------- fairness
    d.h1("2. How the comparison is kept fair")
    d.p("A benchmark is only useful if the *only* difference between the two runs is the thing being tested. "
        "The project enforces this in code:")
    d.table(["Rule", "How it is implemented"], [
        ["Same application logic", "app.py, classifier.py, pipeline.py, benchmark.py, templates and static files are "
         "byte-identical in cpu-vm/ and gpu-vm/. Only config.py sets DEVICE = 'cpu' or 'cuda'."],
        ["Same architecture and weights", "torchvision ResNet-50 with IMAGENET1K_V2 weights. The SHA-256 of the "
         "weights file is shown in the app and recorded in every CSV."],
        ["Same dataset and resolution", "Identical 224 x 224 JPEGs; a dataset fingerprint (SHA-256 of all files) "
         "is recorded in every benchmark."],
        ["Same preprocessing", "Resize(224) > CenterCrop(224) > ToTensor > Normalize(ImageNet mean/std)."],
        ["Same inference settings", "model.eval(), torch.inference_mode(), FP32, same batch sizes (1/8/16/32)."],
        ["Explicit device, no fallback", "CPU: device=cpu. GPU: device=cuda; if CUDA is unavailable the app shows an "
         "error and refuses to run. The model's parameter device is checked after loading."],
        ["Correct GPU timing", "torch.cuda.synchronize() before starting and before stopping each inference timer "
         "(GPU work is asynchronous)."],
        ["Warm-up", "Untimed warm-up batches at start-up and before each batch size (CUDA context, cuDNN kernel "
         "selection, memory pools and CPU thread pools are initialised outside the measurement)."],
        ["Repetitions", "At least 3 timed repetitions per batch size; the median is reported."],
        ["One job at a time", "A single worker thread runs jobs sequentially so uploads never overlap."],
    ], widths=[4.4, 12.0], font=9)

    d.h2("What is measured")
    d.table(["Metric", "Meaning"], [
        ["Model loading time", "Build ResNet-50 + load weights + move to device (at application start; the one-time "
         "download is excluded)."],
        ["Preprocessing time", "Decoding each JPEG and turning it into a normalised tensor (CPU work on both VMs)."],
        ["Inference time", "Forward pass for each batch, including the copy to the GPU, CUDA-synchronised."],
        ["Per-image inference time", "Batch inference time divided by the number of images in that batch."],
        ["Total server processing time", "Upload validation + preprocessing + inference (network upload excluded)."],
        ["Average time per image", "Total server processing time / successful images."],
        ["Images per second", "Successful images / total time (end-to-end) - and / inference time (inference-only)."],
        ["CPU utilisation", "Average and peak system CPU % sampled during the job (psutil)."],
        ["GPU utilisation, GPU memory", "Average/peak GPU % and peak memory from nvidia-smi; PyTorch peak allocation."],
        ["Successful classifications", "Images classified; failed images are listed separately with the reason."],
    ], widths=[4.6, 11.8], font=9)
    d.callout("warning", "Predictions and confidence scores are the model's best guess. They are not guaranteed to "
                         "be correct, and a high confidence can still be wrong. The CPU and GPU should produce the "
                         "same predictions (tiny numerical differences in the last decimal places are normal).")

    # ------------------------------------------------------------- instructor guide
    d.page_break()
    d.h1("3. Instructor demonstration guide")
    d.p("Suggested timing for a 3-hour session. If VM creation is slow, create both VMs and run the installers "
        "before the class (Azure-VM-Setup guide), and use the class time for Steps 10-22 as a walk-through.")
    d.table(["#", "Step", "Time", "What to do / say"], [
        ["1", "Explain AI fundamentals", "10 min", "AI > ML > Deep Learning > Generative AI diagram (AI-Fundamentals)."],
        ["2", "Explain Computer Vision", "5 min", "Machines extracting meaning from images; real examples."],
        ["3", "Explain image classification", "5 min", "One label + confidence per image; 1,000 ImageNet classes."],
        ["4", "Explain pretrained models", "5 min", "Training already done; we download weights (~100 MB)."],
        ["5", "Explain CPU architecture", "5 min", "Few powerful cores, low latency, general purpose."],
        ["6", "Explain GPU architecture", "5 min", "Thousands of simple cores, high memory bandwidth, Tensor Cores."],
        ["7", "Explain parallel processing", "5 min", "Matrix multiplication: every output cell is independent."],
        ["8", "Explain CUDA", "5 min", "Driver vs CUDA runtime vs Toolkit vs PyTorch build (stack diagram)."],
        ["9", "Explain inference", "5 min", "Forward pass only; image > tensor > ResNet-50 > softmax > label."],
        ["10", "Create the CPU VM", "10 min", "Show RG, VNet, subnets, NSG rules (SSH from /32 only), VM create."],
        ["11", "Deploy the CPU application", "10 min", "scp files, ./install.sh, ./run.sh in tmux, SSH tunnel :5000."],
        ["12", "Upload one image", "5 min", "image004.jpg, batch 16 - read every field of the dashboard."],
        ["13", "Upload 100 images", "5 min", "Select all 100, batch 16, watch progress, download CSV."],
        ["14", "Record CPU performance", "10 min", "Run the benchmark; fill in Worksheet table A."],
        ["15", "Create the GPU VM", "10 min", "Quota check, NC4as_T4_v3, Secure Boot off; talk about cost."],
        ["16", "Deploy the GPU application", "15 min", "Driver + reboot, nvidia-smi, ./install.sh, ./run.sh, tunnel :5001."],
        ["17", "Verify GPU detection", "5 min", "torch.cuda.is_available() = True; System page shows Tesla T4, cuda:0."],
        ["18", "Upload the same image", "5 min", "Same image004.jpg, same batch size - compare with Step 12."],
        ["19", "Upload the same 100 images", "5 min", "Run `watch -n 1 nvidia-smi` beside the browser."],
        ["20", "Record GPU performance", "10 min", "Run the benchmark; fill in Worksheet table B."],
        ["21", "Compare results", "10 min", "compare.py chart; tables A vs B; speed-up per batch size."],
        ["22", "Explain why performance differs", "10 min", "Use the discussion points in Section 5."],
    ], widths=[0.8, 4.3, 1.6, 9.7], font=8.8)

    d.h2("Demonstration tips")
    d.bullets([
        "Arrange two browser windows side by side: CPU app (blue header, `localhost:5000`) and GPU app (green "
        "header, `localhost:5001`). The colour makes it obvious which machine is which.",
        "Before the class, run each benchmark once so model weights are downloaded and caches are warm.",
        "Start the 100-image upload on both VMs at the same time and let the class watch which progress bar finishes "
        "first - then look at the measured numbers, not just the impression.",
        "Open the System page on the GPU VM during a batch: GPU utilisation jumps, CPU stays moderate.",
        "Show a wrong or low-confidence prediction (for example image002.jpg, an unusual recumbent tricycle) to "
        "discuss that confidence is not certainty.",
        "Show the failed-images table by uploading a .gif or a renamed text file - the app rejects it safely.",
        "Show fairness: compare the Weights SHA-256 on both System pages; run `diff -r cpu-vm gpu-vm` on the laptop.",
        "Show VNet connectivity: on the GPU VM run `curl http://10.50.1.4:5000/health` (the CPU VM's private IP; "
        "check it with `az vm list-ip-addresses -g $RG -o table`).",
    ])

    d.h2("Commands the instructor will use during the class")
    d.code("# laptop - two tunnels (two terminals)\n"
           "ssh -i ~/.ssh/azure-ai-lab -N -L 5000:localhost:5000 azureuser@$CPU_IP\n"
           "ssh -i ~/.ssh/azure-ai-lab -N -L 5001:localhost:5000 azureuser@$GPU_IP\n\n"
           "# each VM - start the app (inside tmux) and run the benchmark\n"
           "cd ~/azure-ai-image-classification/cpu-vm   # or gpu-vm\n"
           "./run.sh                 # web application\n"
           "./run.sh benchmark       # 1, 8, 16, 32 x 3 repetitions, median\n\n"
           "# GPU VM - live GPU view\nwatch -n 1 nvidia-smi")

    # ------------------------------------------------------------- worksheet
    d.page_break()
    d.h1("4. Results worksheet (fill in with YOUR measured values)")
    d.p("Copy the median values from `performance-summary.txt` (or the Benchmark page) on each VM. Do not use "
        "values from another class or from the Internet - the purpose is to measure.")
    hdr = ["Batch size", "Total time (s)", "Inference (s)", "ms / image", "Images / s", "CPU % avg", "GPU % avg", "GPU MB peak"]
    blank = [[b, "", "", "", "", "", "", ""] for b in (1, 8, 16, 32)]
    w = [1.9, 2.1, 2.0, 2.0, 2.0, 2.0, 2.0, 2.4]
    d.h2("Table A - CPU VM (Standard_D8as_v5)")
    d.table(hdr, blank, widths=w, font=9)
    d.h2("Table B - GPU VM (Standard_NC4as_T4_v3)")
    d.table(hdr, blank, widths=w, font=9)
    d.h2("Table C - Comparison")
    d.table(["Batch size", "CPU images/s", "GPU images/s", "Speed-up (CPU time / GPU time)", "Inference-only speed-up"],
            [[b, "", "", "", ""] for b in (1, 8, 16, 32)], widths=[2.2, 3.0, 3.0, 4.3, 3.9], font=9)
    d.h2("Table D - Single image and 100-image uploads in the browser")
    d.table(["Measurement", "CPU VM", "GPU VM"], [
        ["Model loading time (s)", "", ""], ["1 image - total server processing time (ms)", "", ""],
        ["1 image - inference time (ms)", "", ""], ["100 images - total server processing time (s)", "", ""],
        ["100 images - average processing time per image (ms)", "", ""], ["100 images - images per second", "", ""],
        ["Predicted label for image004.jpg (and confidence)", "", ""],
        ["Number of failed images", "", ""],
    ], widths=[8.4, 4.0, 4.0], font=9)
    d.h2("Table E - Predictions check")
    d.table(["Question", "Answer"], [
        ["Top-1 matches expected label (from performance-summary.txt)", ""],
        ["Expected label in top-5", ""],
        ["Do CPU and GPU give the same top-1 label for every image?", ""],
        ["One wrong prediction you found (file, predicted, expected, confidence)", ""],
    ], widths=[10.0, 6.4], font=9)

    # ------------------------------------------------------------- discussion
    d.h1("5. Interpreting the results - why performance differs")
    d.p("Discuss each point using the numbers in the worksheet. These are explanations of typical behaviour - "
        "always check them against what *you* measured.")
    d.bullets([
        "**Parallel hardware:** ResNet-50 needs about 4 billion multiply-adds per image. The T4 runs thousands of "
        "them at once (and has Tensor Cores); 8 vCPUs run far fewer simultaneously.",
        "**Batch size:** larger batches give the GPU more parallel work and amortise fixed overheads (kernel "
        "launches, host-to-device copies). Look at how GPU images/s changes from batch 1 to 32 compared with the CPU.",
        "**Fixed overheads at batch size 1:** for a single image the GPU's advantage is smaller, because copying data "
        "and launching ~50 layers of kernels takes time regardless of how little maths there is.",
        "**The CPU still matters on the GPU VM:** JPEG decoding and preprocessing run on the CPU on both VMs. The GPU "
        "VM has only 4 vCPUs, so end-to-end speed-up is smaller than inference-only speed-up (Amdahl's law).",
        "**Utilisation:** compare CPU % on the CPU VM (busy) with GPU % on the GPU VM. A GPU that is not near 100 % "
        "is waiting for data - a sign that the CPU-side pipeline is the bottleneck.",
        "**Memory:** GPU memory peak grows with batch size (activations). The weights themselves are only ~100 MB.",
        "**Same answers:** both VMs give the same predictions - hardware changes speed and cost, not the model's knowledge.",
        "**Cost:** compare the hourly price of both VM sizes (Azure pricing calculator) with images per second. "
        "Cost per 1,000 images can favour the GPU even though its hourly price is higher.",
        "**Possible next steps:** FP16 / mixed precision on Tensor Cores, TensorRT or ONNX Runtime, more data-loader "
        "workers, larger GPUs. Each would change the numbers - and each must be applied to both sides for fairness.",
    ])

    d.h2("Questions to ask students during the session")
    d.table(["When", "Question", "Points to listen for"], [
        ["Fundamentals", "Is image classification an example of Generative AI?", "No - it chooses an existing label."],
        ["Fundamentals", "Where does the model's 'knowledge' live?", "In the weights file (~25.6 M numbers)."],
        ["Fundamentals", "Why don't we train the model in this lab?", "Training needs huge data and GPU-days; we reuse pretrained weights."],
        ["Architecture", "Why does a GPU have so many cores if each is weaker?", "Throughput over latency; parallel maths."],
        ["Architecture", "What kind of maths dominates a CNN?", "Matrix multiplication / convolution (multiply-add)."],
        ["CUDA", "If we install the CUDA Toolkit, will CPU-only PyTorch use the GPU?", "No - the PyTorch build must be CUDA-enabled."],
        ["CUDA", "What does the 'CUDA Version' in nvidia-smi mean?", "Highest CUDA version the driver supports."],
        ["Azure", "Why put the VMs in separate subnets?", "Separate security boundary/NSG rules, address planning."],
        ["Azure", "Why restrict SSH to the instructor's /32?", "Reduce attack surface; Internet scanners constantly probe port 22."],
        ["Azure", "Why use an SSH tunnel instead of opening port 5000?", "Encrypted, authenticated, no extra public port."],
        ["Azure", "How do the VMs reach the Internet to install packages?", "Public IP + NSG AllowInternetOutBound (or NAT Gateway)."],
        ["Measuring", "Why do we warm up before timing?", "First-run initialisation would distort measurements."],
        ["Measuring", "Why call torch.cuda.synchronize()?", "GPU work is asynchronous; otherwise we time the queueing."],
        ["Measuring", "Why report the median of three runs?", "Reduces the effect of random noise and outliers."],
        ["Results", "Why is the speed-up different at batch size 1 and 32?", "Overheads vs parallel work; GPU utilisation."],
        ["Results", "Why is end-to-end speed-up lower than inference-only speed-up?", "CPU preprocessing is shared; Amdahl's law."],
        ["Results", "The model says 90 % 'wolf' for a husky. Is the model broken?", "Confidence is not correctness."],
        ["Cost", "Which VM is cheaper per 1,000 images?", "Hourly price / images per hour - use the measured numbers."],
        ["Cost", "What still costs money after deallocating a VM?", "Disks, public IPs (Standard), snapshots."],
    ], widths=[2.4, 7.4, 6.6], font=8.6)

    # ------------------------------------------------------------- cleanup
    d.page_break()
    d.h1("6. Cleanup and cost control")
    d.callout("danger", "GPU VMs are among the more expensive Azure resources and are billed for every minute they "
                        "are allocated - even when nobody is using them. Never leave the GPU VM running after the "
                        "demonstration.")
    d.h2("Stopping the application vs deallocating the VM")
    d.table(["Action", "Command", "What stops", "Still billed"], [
        ["Stop the Flask app", "Ctrl+C in the app window (or `tmux kill-session -t app`)",
         "Only the Python process", "**Everything** - the VM keeps running and is billed"],
        ["Shut down from inside Ubuntu", "`sudo shutdown now`", "The operating system",
         "**Compute is still billed** - the VM stays allocated ('Stopped', not 'Stopped (deallocated)')"],
        ["Deallocate the VM", "`az vm deallocate ...` or Portal > Stop", "Compute (CPU/GPU) billing",
         "OS disk, Standard public IP, snapshots"],
        ["Delete the resource group", "`az group delete ...`", "Everything in the group", "Nothing (from this lab)"],
    ], widths=[3.4, 4.6, 3.6, 4.8], font=9)
    d.h2("Step 1 - Stop the Flask application (each VM)")
    d.code("tmux attach -t app      # re-attach to the window running ./run.sh\n# press Ctrl+C\n"
           "# or, without attaching:\ntmux kill-session -t app\n# then close the SSH tunnels on the laptop with Ctrl+C")
    d.h2("Step 2 - Deallocate the GPU VM and the CPU VM")
    d.code("RG=rg-ai-cpu-gpu-lab\naz vm deallocate --resource-group $RG --name vm-ai-gpu\n"
           "az vm deallocate --resource-group $RG --name vm-ai-cpu\n\n"
           "# confirm: both must show 'VM deallocated'\n"
           "az vm list -d -g $RG --query \"[].{name:name, state:powerState}\" -o table")
    d.p("To continue another day: `az vm start -g $RG -n vm-ai-gpu` (the public IP stays the same with the "
        "Standard SKU static allocation; the app must be started again with ./run.sh).")
    d.h2("Costs that remain after deallocation")
    d.bullets(["**Managed OS disks** (64 GB and 128 GB) are billed per month while they exist.",
               "**Standard public IP addresses** are billed per hour while they exist, even if the VM is deallocated.",
               "Any **snapshots or images** you created.",
               "VNet, subnets and NSGs themselves have no charge; data transfer is billed by volume."])
    d.h2("Optional safety net - automatic shutdown")
    d.code("# deallocates the VMs every day at 17:30 UTC if you forget\n"
           "az vm auto-shutdown -g $RG -n vm-ai-gpu --time 1730\naz vm auto-shutdown -g $RG -n vm-ai-cpu --time 1730")
    d.h2("Step 3 - Delete everything after the class")
    d.code("az group delete --name rg-ai-cpu-gpu-lab --yes --no-wait\n"
           "az group exists --name rg-ai-cpu-gpu-lab      # prints 'false' when deletion is complete (a few minutes)\n"
           "az resource list --resource-group rg-ai-cpu-gpu-lab -o table   # error 'not found' = gone")
    d.p("Deleting the resource group removes both VMs, their disks, network cards, public IPs, the NSGs and the "
        "VNet in one action. Azure may also have created a `NetworkWatcherRG` resource group automatically - it is "
        "free and can be kept. Finally check **Cost Management > Cost analysis** the next day to confirm that "
        "spending has stopped.")
    d.save(path)
