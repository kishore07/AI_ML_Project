"""AI-Fundamentals.docx - beginner-friendly AI concepts for the CPU vs GPU lab."""
from docx_helpers import Doc

TERMS = [
    ("What is Artificial Intelligence (AI)?",
     "Artificial Intelligence is the field of computer science that builds systems able to perform tasks that "
     "normally require human intelligence - such as perceiving images and sound, understanding language, "
     "reasoning, making decisions and learning from experience.",
     "AI is software that can do 'smart' things: recognise a face, understand a sentence, recommend a film. "
     "It is an umbrella term - many different techniques live under it.",
     "Your phone unlocking when it sees your face; a navigation app predicting traffic; a spam filter.",
     "The whole lab is an AI workload: a computer looks at a photograph and decides what is in it.",
     "ai-hierarchy.png"),
    ("What is Machine Learning (ML)?",
     "Machine Learning is a subset of AI in which a system learns a task from data, by adjusting internal "
     "parameters to reduce its error on examples, instead of being programmed with explicit rules.",
     "Instead of writing rules ('if it has whiskers and pointy ears it is a cat'), we show the computer "
     "thousands of labelled examples and it works out the rules by itself.",
     "A bank's fraud detector learns from millions of past transactions which patterns are suspicious.",
     "ResNet-50 learned to recognise objects from 1.28 million labelled photographs - nobody wrote rules for "
     "'what a dog looks like'.", None),
    ("What is Deep Learning?",
     "Deep Learning is a branch of Machine Learning that uses artificial neural networks with many layers "
     "('deep' networks) to learn increasingly abstract representations of data directly from raw input such as "
     "pixels, audio samples or text.",
     "Deep learning stacks many simple learning layers on top of each other. Early layers learn simple things "
     "(edges, colours); later layers combine them into complex things (eyes, wheels, whole objects).",
     "Speech recognition in voice assistants; medical-scan analysis; self-driving car perception.",
     "ResNet-50 is a deep learning model with 50 layers. Deep learning needs huge amounts of arithmetic - "
     "which is exactly why GPUs matter.", None),
    ("What is Generative AI?",
     "Generative AI refers to models that learn the distribution of their training data and can generate new "
     "content - text, images, audio, code or video - that resembles that data, usually in response to a prompt.",
     "Most AI so far *recognises* or *predicts*. Generative AI *creates*: you ask, and it writes an essay or "
     "draws a picture that did not exist before.",
     "Chat assistants writing emails; image generators producing artwork from a sentence; code assistants.",
     "This lab is NOT generative AI. ResNet-50 only classifies - it chooses one of 1,000 existing labels. "
     "However, generative models run on the same kind of GPU infrastructure, at much larger scale.", None),
    ("What is Computer Vision?",
     "Computer Vision is the field of AI that enables computers to extract meaning from images and video: "
     "classifying, detecting and locating objects, segmenting regions, tracking motion and reading text.",
     "Computer vision gives computers 'eyes' - the ability to understand what a camera sees.",
     "Number-plate recognition at car parks; quality inspection on factory lines; counting people in a store.",
     "The lab is a computer vision application: the input is a photograph, the output is a description of it.",
     None),
    ("What is Image Classification?",
     "Image classification is the computer vision task of assigning one label (or a probability distribution "
     "over a fixed set of labels) to an entire image.",
     "You give the model a picture; it answers with a single best label such as 'golden retriever', plus how "
     "sure it is.",
     "Sorting holiday photos into 'beach', 'mountain', 'city'; flagging X-rays as 'normal' or 'abnormal'.",
     "Each of the 100 images is classified into one of the 1,000 ImageNet categories. The app shows the top "
     "prediction and the next four candidates.", None),
    ("What is an AI Model?",
     "An AI model is a mathematical function, defined by an architecture (the structure of computations) and "
     "a set of learned parameters (weights), that maps an input to an output.",
     "A model is like a very complicated recipe: the architecture is the list of steps, the weights are the "
     "exact quantities. Put an image in, get an answer out.",
     "A weather-forecast model, a translation model, a recommendation model.",
     "Our model is ResNet-50: about 25.6 million weights stored in a ~100 MB file.", None),
    ("What is a Pretrained Model?",
     "A pretrained model is a model whose weights have already been learned on a large dataset and are "
     "published so others can use them directly for inference, or adapt them (fine-tune) for a new task.",
     "Someone else has already done the expensive training. You download the finished 'brain' and use it.",
     "Developers download pretrained language models, speech models or vision models instead of training "
     "from scratch, which could cost thousands of GPU-hours.",
     "We download torchvision's pretrained ResNet-50 weights (IMAGENET1K_V2). Training is NOT part of this lab - "
     "both VMs load the identical weights file (the app shows its SHA-256 fingerprint to prove it).", None),
    ("What is an LLM (Large Language Model)?",
     "A Large Language Model is a deep neural network - usually a Transformer - with billions of parameters, "
     "trained on very large text collections to predict the next token, which allows it to generate and "
     "understand natural language.",
     "An LLM has read a huge amount of text and learned how language works so well that it can answer "
     "questions, summarise and write.",
     "Chat assistants, code completion tools, document summarisers. In Azure, LLMs are offered through "
     "services such as Azure AI Foundry / Azure OpenAI.",
     "ResNet-50 is not an LLM - it works with pixels, not words, and has 25.6 million parameters versus "
     "billions. But the infrastructure lesson is the same: bigger models need more GPU memory and compute.",
     None),
    ("What is a Neural Network?",
     "An artificial neural network is a computational model made of layers of simple units ('neurons'). Each "
     "neuron computes a weighted sum of its inputs, adds a bias and applies a non-linear activation function; "
     "the weights are learned from data.",
     "Many tiny calculators connected in layers. Each one multiplies its inputs by learned numbers, adds them "
     "up and passes the result on.",
     "Handwriting recognition on cheques; predicting house prices from features.",
     "ResNet-50 is a neural network; most of its work is multiplying inputs by weights - matrix arithmetic.",
     "neural-network.png"),
    ("What is a CNN (Convolutional Neural Network)?",
     "A Convolutional Neural Network is a neural network that uses convolution layers: small learned filters "
     "slide across the image and respond to local patterns, sharing the same weights at every position. "
     "Stacking such layers builds a hierarchy from edges to textures to object parts to objects.",
     "A CNN looks at an image through many small 'windows', looking for patterns like edges or fur, then "
     "combines what it found into bigger and bigger ideas.",
     "Photo tagging in social media; detecting defects on circuit boards; face detection in cameras.",
     "ResNet-50 is a CNN. Every convolution is millions of multiply-add operations that can be done in "
     "parallel - perfect for a GPU.", None),
    ("What is ResNet-50?",
     "ResNet-50 is a 50-layer convolutional neural network from the 'Residual Network' family (He et al., "
     "Microsoft Research, 2015). Its 'skip connections' add a layer's input to its output, which makes very "
     "deep networks trainable. It has about 25.6 million parameters and needs roughly 4 billion "
     "multiply-add operations per 224 x 224 image.",
     "A famous, well-tested image recognition network. It is deep (50 layers) but uses shortcuts so that "
     "information flows easily through all the layers.",
     "ResNet won the ImageNet competition in 2015 and is still a standard benchmark model used to compare "
     "hardware - including in industry benchmark suites.",
     "Both VMs run torchvision's ResNet-50 with IMAGENET1K_V2 weights (published top-1 accuracy about 80.9 % "
     "on the ImageNet validation set).", None),
    ("What is Inference?",
     "Inference is using a trained model to produce outputs for new inputs: a forward pass through the network "
     "with fixed weights. No learning happens during inference.",
     "Inference is the model 'doing its job' - looking at a new photo and answering.",
     "Every time a voice assistant answers you or a camera recognises a plate, inference is running.",
     "Everything measured in this lab is inference: 100 images through ResNet-50 on a CPU and on a GPU.",
     "inference-pipeline.png"),
    ("What is AI Training?",
     "Training is the process of learning a model's weights from data: repeated forward passes, measuring the "
     "error with a loss function, computing gradients by back-propagation and updating the weights with an "
     "optimiser, over many epochs.",
     "Training is the model 'going to school': it guesses, is told how wrong it was, adjusts itself and "
     "repeats - millions of times.",
     "Training a large language model can occupy thousands of GPUs for weeks.",
     "We skip training completely and use pretrained weights. Training ResNet-50 on ImageNet would take many "
     "GPU-days; inference takes milliseconds per image.", None),
    ("What are Model Weights?",
     "Weights (parameters) are the numerical values inside a model - for example the entries of convolution "
     "filters and fully-connected matrices - that are learned during training and determine the model's output.",
     "Weights are the model's knowledge stored as numbers. Change the weights and you change what the model "
     "recognises.",
     "A downloaded model file (.pth, .safetensors, .onnx) is mostly a big list of weights.",
     "ResNet-50 has about 25.6 million weights. In FP32 each takes 4 bytes, so the file is about 100 MB "
     "(resnet50-11ad3fa6.pth). The benchmark records its SHA-256 on each VM.", None),
    ("What is a Tensor?",
     "A tensor is a multi-dimensional array of numbers with a defined shape and data type; it generalises "
     "scalars (0-D), vectors (1-D) and matrices (2-D) to any number of dimensions. Deep learning frameworks "
     "store all data and weights as tensors.",
     "A tensor is a box of numbers that can have many dimensions: a list, a table, a stack of tables...",
     "A colour photo is a 3-D tensor: height x width x 3 colour channels.",
     "Each image becomes a tensor of shape 3 x 224 x 224 = 150,528 numbers. A batch of 32 images is a 4-D "
     "tensor of shape 32 x 3 x 224 x 224.", None),
    ("What is a Matrix?",
     "A matrix is a two-dimensional rectangular array of numbers arranged in rows and columns. Matrix "
     "multiplication combines two matrices by taking dot products of rows and columns.",
     "A matrix is a table of numbers. Multiplying matrices is the main calculation inside neural networks.",
     "A spreadsheet of marks for students (rows) and subjects (columns) is a matrix.",
     "Convolutions in ResNet-50 are executed as large matrix multiplications - billions of them per batch.",
     "matrix-parallel.png"),
    ("What is a Mathematical Operation (in AI)?",
     "A mathematical operation is a basic arithmetic step such as addition, multiplication or comparison. "
     "Neural-network cost is measured in operations - typically multiply-accumulate (MAC) operations or "
     "floating-point operations (FLOPs).",
     "The model does a huge number of very simple sums: multiply two numbers, add the result to a total, "
     "and repeat.",
     "A calculator does one operation at a time; a GPU does trillions per second.",
     "One ResNet-50 image needs about 4 billion multiply-adds, so 100 images need about 400 billion. The "
     "hardware that does these fastest wins the benchmark.", None),
    ("What is Parallel Processing?",
     "Parallel processing is executing many computations simultaneously on multiple processing units, by "
     "splitting a problem into independent parts.",
     "Instead of one person doing 1,000 sums one after another, 1,000 people each do one sum at the same time.",
     "Rendering every pixel of a video game frame at once; many checkout tills open in a supermarket.",
     "Each output value of a matrix multiplication can be computed independently - so a GPU with thousands of "
     "cores can compute thousands of them at the same time.", None),
    ("What is a CPU (Central Processing Unit)?",
     "The CPU is the general-purpose processor of a computer. It has a small number of powerful cores with "
     "large caches, branch prediction and out-of-order execution, optimised for low-latency execution of "
     "varied, sequential instructions.",
     "The CPU is the computer's all-rounder 'brain': very smart and flexible, but it only has a few workers.",
     "Running the operating system, web servers, databases, spreadsheets.",
     "The CPU VM (Standard_D8as_v5) has 8 vCPUs. PyTorch spreads ResNet-50's maths across them with SIMD "
     "vector instructions - but it is still only a handful of cores.", "cpu-vs-gpu.png"),
    ("What is a GPU (Graphics Processing Unit)?",
     "A GPU is a massively parallel processor with thousands of simpler cores and very high memory bandwidth, "
     "originally designed for graphics and now widely used for general-purpose parallel computation "
     "(GPGPU), especially deep learning.",
     "The GPU is a huge team of simple workers. Each is less clever than a CPU core, but together they finish "
     "repetitive maths far faster.",
     "Gaming graphics, video encoding, scientific simulation, AI training and inference.",
     "The GPU VM has an NVIDIA Tesla T4: 2,560 CUDA cores, 320 Tensor Cores and 16 GB of GPU memory.", None),
    ("What is CUDA?",
     "CUDA (Compute Unified Device Architecture) is NVIDIA's parallel computing platform and programming "
     "model, consisting of the driver API, the CUDA runtime, compilers and accelerated libraries (cuBLAS, "
     "cuDNN...), which lets software run general computations on NVIDIA GPUs.",
     "CUDA is the 'language and toolkit' that lets programs like PyTorch give work to an NVIDIA GPU.",
     "Scientific codes, video tools and every major deep learning framework use CUDA to access NVIDIA GPUs.",
     "The GPU VM installs a CUDA-enabled PyTorch build and sets device = 'cuda'. The application refuses to "
     "start if CUDA is unavailable - it never silently uses the CPU instead.", "gpu-stack.png"),
    ("What is VRAM (GPU memory)?",
     "VRAM (video RAM, GPU memory) is the high-bandwidth memory attached to the GPU. Model weights, input "
     "tensors and intermediate activations must be in VRAM for the GPU to process them.",
     "VRAM is the GPU's own fast workspace. If the model and data do not fit, the GPU cannot run them.",
     "Large language models need tens to hundreds of GB of VRAM, so they are spread across several GPUs.",
     "The T4 has 16 GB. ResNet-50 weights use ~100 MB; activations grow with batch size. The app and "
     "benchmark report peak GPU memory - compare batch size 1 and 32.", None),
    ("What is Quantization?",
     "Quantization reduces the numerical precision of a model's weights and/or activations (for example from "
     "32-bit floating point to 16-bit floating point or 8-bit integers) to reduce memory use and increase "
     "speed, usually with a small loss of accuracy.",
     "Storing numbers with fewer digits: the model gets smaller and faster, but slightly less precise.",
     "LLMs are often quantised to 8 or 4 bits so they fit on smaller GPUs or laptops.",
     "Both VMs deliberately use FP32 (no quantization) so the comparison is fair. A possible extension "
     "exercise is to try FP16 on the T4's Tensor Cores.", None),
    ("What is Tokenization?",
     "Tokenization is the process of splitting raw input (usually text) into a sequence of discrete units "
     "called tokens and mapping each to an integer ID from a fixed vocabulary, so a model can process it.",
     "Chopping text into small pieces (words or parts of words) and giving each piece a number.",
     "'unbelievable' might become the tokens 'un', 'believ', 'able'.",
     "Tokenization is used by language models, not by ResNet-50. Our 'equivalent' step is preprocessing: "
     "turning an image into a tensor of numbers.", None),
    ("What are Tokens?",
     "Tokens are the basic units of input and output for language models; model limits (context window) and "
     "costs of hosted LLMs are measured in tokens.",
     "Tokens are the 'pieces' a language model reads and writes - roughly three-quarters of an English word "
     "on average.",
     "A hosted LLM service bills per 1,000 or 1,000,000 tokens processed.",
     "Not used by ResNet-50 - included so you can compare vision models with language models. Throughput "
     "for LLMs is measured in tokens per second; in this lab it is images per second.", None),
    ("What is Model Latency?",
     "Latency is the time taken to produce a result for one request - from input to output - usually "
     "reported in milliseconds (often as median and tail percentiles such as p95).",
     "How long you wait for one answer.",
     "A self-driving car needs very low latency: it must recognise a pedestrian in milliseconds.",
     "With batch size 1, the 'average processing time per image' is close to the per-image latency.", None),
    ("What is Throughput?",
     "Throughput is the amount of work completed per unit of time - for image classification, images per "
     "second.",
     "How many answers you get per second when many requests are processed.",
     "A photo-sharing site classifying millions of uploaded photos per hour cares about throughput.",
     "The headline number of this lab is images per second on the CPU VM vs the GPU VM, at batch sizes 1, 8, "
     "16 and 32.", None),
    ("What is Batch Processing?",
     "Batching groups several inputs into a single tensor so the model processes them in one forward pass, "
     "improving hardware utilisation at the cost of waiting until the batch is assembled.",
     "Instead of washing one plate at a time, you fill the dishwasher and wash 32 at once.",
     "Offline jobs such as nightly classification of all new product photos.",
     "Try batch sizes 1, 8, 16 and 32. GPUs usually gain much more from bigger batches than CPUs, because "
     "more parallel work keeps more of their cores busy.", None),
    ("What is Model Accuracy?",
     "Accuracy is the fraction of predictions that match the correct (ground-truth) labels on a labelled "
     "evaluation set. Top-1 accuracy counts only the first prediction; top-5 accuracy counts a hit if the "
     "correct label is anywhere in the five most likely predictions.",
     "How often the model is right, measured on data where we already know the answers.",
     "A medical model with 95 % accuracy is still wrong for 1 patient in 20.",
     "predictions.csv compares each prediction with the expected ImageNet label from dataset-readme.csv, and "
     "performance-summary.txt reports top-1 and top-5 matches. CPU and GPU should give the same predictions - "
     "hardware changes speed, not knowledge.", None),
    ("What is a Confidence Score?",
     "A confidence score is the probability the model assigns to a prediction, typically from a softmax over "
     "all classes. It expresses the model's belief, not a guarantee of correctness, and is often poorly "
     "calibrated.",
     "How sure the model *says* it is. A model can be very sure and still wrong.",
     "A model may say 'wolf 92 %' for a husky photographed in snow - confident but incorrect.",
     "The app shows confidence for every image. Predictions and confidence scores are NOT guaranteed to be "
     "correct - discuss the low-confidence and wrong examples with the class.", None),
    ("What is an Epoch?",
     "An epoch is one complete pass of the training algorithm over the entire training dataset.",
     "One epoch = the model has seen every training example once.",
     "Training often runs for tens to hundreds of epochs.",
     "Epochs only exist in training. The original ResNet-50 recipe trained for about 90 epochs on ImageNet; "
     "torchvision's improved V2 weights used a much longer recipe (600 epochs). We run zero epochs - we only "
     "do inference.", None),
    ("What is a Dataset?",
     "A dataset is a structured collection of data examples, often with labels, used for training, "
     "validating or testing a model.",
     "A collection of examples, like a folder of labelled photos.",
     "Collections of labelled X-rays, recorded speech with transcripts, or customer reviews with ratings.",
     "Our dataset is 100 real photographs (224 x 224 JPEG), listed with expected categories in "
     "dataset-readme.csv. The same files are copied to cpu-images and gpu-images.", None),
    ("What is ImageNet?",
     "ImageNet is a large visual database organised by the WordNet hierarchy (about 14 million images). Its "
     "ILSVRC subset 'ImageNet-1k' contains about 1.28 million training images and 50,000 validation images "
     "across 1,000 categories and is the standard benchmark for image classification.",
     "ImageNet is the famous 'school textbook' that most image models learned from: a million photos of "
     "1,000 kinds of things.",
     "The ImageNet challenge (2010-2017) drove the deep learning revolution in computer vision.",
     "ResNet-50 can only answer with one of the 1,000 ImageNet-1k categories. That is why an apple appears "
     "as 'Granny Smith' and a motorbike as 'moped' - those are ImageNet's category names.", None),
]


def build(path):
    d = Doc("AI Fundamentals",
            "Beginner's guide for the Azure AI Image Classification - CPU vs GPU practical",
            ["Audience: students new to AI who have completed Azure fundamentals, VMs, VNets, NSGs and NAT Gateway.",
             "Use: read before the practical, and as a reference during the class."],
            "AI Fundamentals · Azure AI Image Classification - CPU vs GPU Lab")

    d.h1("How to use this guide")
    d.p("This guide explains the AI vocabulary you will hear during the practical. Every term has four parts:")
    d.bullets(["**Technical definition** - the precise meaning used by engineers.",
               "**In simple words** - an everyday explanation.",
               "**Real-world example** - where you meet it in real life.",
               "**In this lab** - how it connects to the CPU vs GPU practical."])
    d.p("In the practical we upload 100 photographs to two Azure Ubuntu VMs - one with only CPUs and one with an "
        "NVIDIA T4 GPU - and run exactly the same pretrained ResNet-50 image classifier on both. We then measure "
        "and compare how fast each machine is.")
    d.callout("lab", "Keep one question in mind while reading: *what kind of arithmetic does an AI model do, and "
                     "which processor is best at that arithmetic?*")

    d.h1("Part A - Key terms")
    for i, (name, definition, simple, example, lab, fig) in enumerate(TERMS, start=1):
        d.term(i, name, definition, simple, example, lab, figure=fig,
               fig_width=10 if fig in ("ai-hierarchy.png",) else 14)

    d.page_break()
    d.h1("Part B - Concepts for the practical")

    d.h2("CPU vs GPU comparison")
    d.table(["Characteristic", "CPU (central processing unit)", "GPU (graphics processing unit)"], [
        ["Design goal", "Low latency for varied, sequential tasks", "High throughput for massively parallel tasks"],
        ["Number of cores", "Few (lab VM: 8 vCPUs)", "Thousands (T4: 2,560 CUDA cores + 320 Tensor Cores)"],
        ["Core complexity", "Complex: branch prediction, large caches", "Simple: optimised for arithmetic"],
        ["Memory", "System RAM (lab VM: 32 GB)", "Dedicated VRAM (T4: 16 GB GDDR6, ~320 GB/s)"],
        ["Best at", "Operating system, web server, file decoding, control logic",
         "Matrix multiplication, convolutions, graphics"],
        ["In this lab", "Runs everything on the CPU VM; on both VMs it decodes JPEGs and preprocesses",
         "Runs the ResNet-50 forward pass on the GPU VM"],
        ["Programming", "Any language; PyTorch uses optimised CPU libraries",
         "Needs CUDA: NVIDIA driver + CUDA-enabled PyTorch"],
    ], widths=[3.4, 6.5, 6.5])

    d.h2("Why AI workloads use GPUs")
    d.numbered([
        "**Neural networks are mostly matrix maths.** About 4 billion multiply-adds per ResNet-50 image.",
        "**That maths is parallel.** Each output value can be computed independently of the others.",
        "**GPUs have thousands of cores** and Tensor Cores built specifically for matrix multiplication.",
        "**GPUs have very high memory bandwidth**, so they can feed weights and activations to the cores quickly.",
        "**Batching multiplies the benefit.** A batch of 32 images gives the GPU 32 times more parallel work at once.",
        "**Software is ready.** PyTorch, CUDA, cuBLAS and cuDNN make GPU acceleration a one-line change "
        "(`device='cuda'`).",
    ])
    d.callout("warning", "GPUs are not automatically faster for everything. For one tiny request, the overhead of "
                         "copying data to the GPU and launching work can hide the benefit. JPEG decoding still runs "
                         "on the CPU. The lab measures these effects separately - look at the results for batch "
                         "size 1 versus 32.")

    d.h2("How an AI model processes an image")
    d.figure("inference-pipeline.png", 16)
    d.numbered([
        "**Read the file.** The JPEG/PNG is decoded into pixels (CPU).",
        "**Preprocess.** Resize so the shorter side is 224 px, centre-crop to 224 x 224, convert to numbers "
        "between 0 and 1 and normalise with the ImageNet mean and standard deviation.",
        "**Make a tensor.** 3 colour channels x 224 x 224 = 150,528 numbers; several images are stacked into a batch.",
        "**Forward pass.** The tensor flows through ResNet-50's 50 layers of convolutions (CPU on the CPU VM, GPU "
        "on the GPU VM).",
        "**Scores.** The last layer outputs 1,000 scores, one per ImageNet category.",
        "**Softmax.** Scores are converted into probabilities that add up to 100 %.",
        "**Answer.** The highest probability is the prediction; its probability is the confidence score.",
    ])

    d.h2("How inference works")
    d.p("During inference the weights are frozen: the model only performs the forward pass. In PyTorch the lab "
        "code calls `model.eval()` (switch layers such as batch-normalisation to inference behaviour) and "
        "`torch.inference_mode()` (do not record information needed for training). On the GPU, PyTorch queues "
        "work asynchronously, so the benchmark calls `torch.cuda.synchronize()` before stopping each timer - "
        "otherwise it would measure only how long it took to *queue* the work, not to *do* it.")

    d.h2("Difference between training and inference")
    d.figure("training-vs-inference.png", 15)
    d.table(["", "Training", "Inference"], [
        ["Goal", "Learn the weights", "Use the weights to make predictions"],
        ["Data", "Large labelled dataset (ImageNet: 1.28 M images)", "New, unlabelled inputs (our 100 photos)"],
        ["Passes", "Forward + backward pass, weight update", "Forward pass only"],
        ["Repetitions", "Many epochs", "Once per input"],
        ["Compute cost", "Very high (GPU-days to GPU-years)", "Low per input (milliseconds)"],
        ["Memory", "Weights + activations + gradients + optimiser state", "Weights + activations"],
        ["Who does it", "Model builders, research teams", "Applications in production - and this lab"],
    ], widths=[3.0, 6.7, 6.7])

    d.h2("Why GPUs are useful for matrix operations")
    d.p("Multiplying a 1,000 x 1,000 matrix by another needs one billion multiply-adds. Every one of the million "
        "output cells is an independent dot product, so the work can be split across as many cores as are "
        "available. A CPU core processes a few of these at a time using vector (SIMD) instructions; a GPU "
        "schedules thousands of threads at once, and its Tensor Cores multiply small matrix tiles in a single "
        "instruction. Convolution layers - the core of ResNet-50 - are converted by cuDNN into exactly these "
        "matrix multiplications.")
    d.figure("matrix-parallel.png", 14)

    d.h2("Why AI requires memory")
    d.bullets([
        "**Weights:** ResNet-50 has 25.6 M parameters x 4 bytes (FP32) = about 100 MB. A 7-billion-parameter LLM "
        "needs about 14 GB in 16-bit precision - just for the weights.",
        "**Activations:** the intermediate results of every layer. They grow with batch size and image resolution.",
        "**Input data:** a batch of 32 images is 32 x 150,528 x 4 bytes = about 19 MB of tensor data.",
        "**Framework overhead:** CUDA context, cuDNN workspaces and PyTorch's memory cache (several hundred MB on a GPU).",
        "If the total exceeds GPU memory you get a *CUDA out of memory* error - reduce the batch size or use a GPU "
        "with more VRAM.",
    ])
    d.callout("lab", "Watch GPU memory on the GPU VM with `nvidia-smi` or the app's System page while you change "
                     "the batch size from 1 to 32.")

    d.h2("How AI workloads are deployed in Azure")
    d.table(["Option", "What it is", "When it is used"], [
        ["Azure Virtual Machines (N-series)", "You manage the OS, drivers and software (this lab). NC-series "
         "(e.g. NCasT4_v3) for inference and smaller training; ND-series for large-scale training; NV-series "
         "for visualisation.", "Full control, learning, custom stacks, lift-and-shift"],
        ["Azure Machine Learning", "Managed platform for training jobs, model registry and managed online "
         "endpoints on CPU or GPU compute.", "MLOps, repeatable training and deployment"],
        ["Azure Kubernetes Service (AKS)", "Containers on Kubernetes with GPU node pools.",
         "Scalable microservices and many models in production"],
        ["Azure AI Foundry / Azure OpenAI", "Hosted foundation models and LLMs consumed via API.",
         "Use generative AI without managing GPUs"],
        ["Azure AI Vision (Azure AI services)", "Pre-built computer vision APIs (tagging, OCR...).",
         "Add vision features quickly without a custom model"],
    ], widths=[4.2, 7.4, 4.8])
    d.p("In this practical we deliberately use plain VMs so that every layer is visible: VNet, subnet, NSG, "
        "public IP, Ubuntu, NVIDIA driver, CUDA-enabled PyTorch, the model and the web application.")

    d.h2("Quick self-check questions")
    d.numbered([
        "Is ResNet-50 an example of Generative AI? Why or why not?",
        "What is the difference between a tensor and a matrix?",
        "Why do we call `torch.cuda.synchronize()` before stopping a GPU timer?",
        "Why could the GPU be only slightly faster than the CPU with batch size 1?",
        "Both VMs return the same predictions. Why does the hardware not change the answer?",
        "A prediction shows 95 % confidence but is wrong. How is that possible?",
        "What happens if the batch is too big for 16 GB of VRAM?",
        "Which part of the processing still runs on the CPU on the GPU VM?",
    ])
    d.save(path)
