# Understanding the Classification results page

After you upload photos and click **Classify**, the app shows a **Classification results** page. This guide
explains every part of that page in simple words.

The example values below come from a real run: **one photo** (`image001.jpg`, a green apple) on the **GPU VM**
with **batch size 16**.

The page has four parts, from top to bottom:

1. **Header**: which job this is and where it ran
2. **Summary dashboard**: the timing and usage cards
3. **Successful classifications**: what the AI saw in each photo (**the actual answer**)
4. **Failed images**: only shown if some files could not be used

---

## 1. Header

```
Classification results
Job 31e169ee · 2026-12-09T23:35:37+00:00 UTC · GPU (CUDA) · Tesla T4 · batch size 16
```

| Part | Meaning |
|---|---|
| `Job 31e169ee` | A short ID for this upload. Every upload is a new job, and all jobs are listed on the **History** page. |
| `2026-12-09T23:35:37 UTC` | When the job ran, in UTC time |
| `GPU (CUDA) · Tesla T4` | It ran on the GPU, a Tesla T4. On the CPU VM this shows `CPU` and the processor name. |
| `batch size 16` | How many photos the model processes at once (see section 5) |
| **New upload** button | Go back and classify more photos |
| **Download CSV report** button | Download every result as a spreadsheet file (see section 6) |

---

## 2. The answer: "Successful classifications" table

Scroll to the **bottom of the page**. The table there is the AI's answer for each photo.

| # | Image | Filename | Predicted category | Confidence | Other top-5 candidates | Preprocess (ms) | Inference (ms) |
|---|---|---|---|---|---|---|---|
| 1 | 🍏 | image001.jpg | **Granny Smith** | 42.7% | lemon (0.8%), fig (0.7%), acorn (0.5%), banana (0.5%) | 3.62 | 68.73 |

| Column | What it means | In our example |
|---|---|---|
| **Predicted category** | The model's best guess of what is in the photo | **Granny Smith**, a variety of green apple. ✅ Correct. |
| **Confidence** | How sure the model is about that guess (0-100%). The green bar shows the same number. | 42.7% |
| **Other top-5 candidates** | The model's 2nd to 5th guesses | lemon, fig, acorn, banana, all under 1% |
| **Preprocess (ms)** | Time to prepare this photo for the model | 3.62 ms |
| **Inference (ms)** | Time the AI model spent on this photo | 68.73 ms |

### Why does it say "Granny Smith" and not "apple"?

The model, ResNet-50, learned **1,000 fixed categories** from a famous dataset called **ImageNet**. That list
has no plain "apple" category. Green apples are listed under the name *Granny Smith*. The same happens with
other photos:

- Dogs are named by **breed**, for example *golden retriever* or *pug*.
- A motorcycle may be called *moped* or *motor scooter*.
- A phone is called *cellular telephone*.

### Why is the confidence "only" 42.7%?

The model always shares out **100% across all 1,000 categories**. Here Granny Smith got 42.7%, and the
next-best guess (lemon) got only 0.8%. So the model is very clearly choosing "apple". The rest is spread in tiny
amounts over hundreds of other categories.

| Confidence | How to read it |
|---|---|
| Above 70% | The model is very sure. It is usually right. |
| 30-70%, far ahead of the 2nd guess | The model is fairly sure. It is often right. |
| Below 20%, or close to the 2nd guess | The model is guessing. Be careful. |

> **Important:** the model **always** gives an answer, even for a photo of something it has never learned
> (for example a person, because there is no "person" category). Confidence is the model's own estimate. It is
> **not** a guarantee that the answer is correct.

---

## 3. Summary dashboard (the cards)

These cards measure the **time** and the **hardware usage** for the whole job.

### Where it ran

| Card | Example | Meaning |
|---|---|---|
| **Execution mode** | GPU (CUDA), Tesla T4 | Which processor ran the AI model. *GPU (CUDA)* means the graphics card did the work. On the CPU VM it shows *CPU*. |
| **Images** | 1 / 1, 0 failed | Photos classified successfully / photos uploaded. *Failed* counts files that could not be used (wrong format, broken file). |

### Time for the whole job

| Card | Example | Meaning |
|---|---|---|
| **Total server processing time** | 0.077 s | All the work the server did for this upload: checking the files + preparing the photos + running the model |
| **Throughput** | 12.94 img/s | **Images per second** = photos ÷ total server time. **Higher is better.** This is the main speed number to compare CPU and GPU. |
| **Avg processing time / image** | 77.29 ms | Total server time ÷ number of photos. **Lower is better.** |

### The time split into steps

Every photo goes through three steps on the server:

```
 upload validation  ->  preprocessing  ->  inference (the AI model)
     0.004 s              0.004 s            0.069 s
```

| Card | Example | Meaning |
|---|---|---|
| **Upload validation time** | 0.004 s | Saving the uploaded files and checking they are real JPG/PNG images (security check) |
| **Total preprocessing time** | 0.004 s | Getting each photo ready for the model: open it, resize it to 224 × 224 pixels, and turn the pixels into numbers. This step runs on the **CPU on both VMs**. |
| **Total inference time** | 0.069 s | The time the **AI model** spent "thinking". This is the step that runs on the **GPU** on the GPU VM, and where the big speed difference appears. |
| **Avg inference time / image** | 68.73 ms (14.5 img/s) | Inference time ÷ number of photos. The small text shows the speed of the model alone, in images per second. |
| **Model loading time** | 0.438 s | Time to load the AI model into memory when the app **started**. It happens once, not for each upload. |

### Hardware usage during the job

| Card | Example | Meaning |
|---|---|---|
| **CPU utilisation** | 0.0% | How busy the VM's CPU was during the job (average and peak) |
| **GPU utilisation** | – % | How busy the GPU was (GPU VM only; the CPU VM shows *n/a*) |
| **GPU memory (nvidia-smi)** | – MB, PyTorch peak 134 MB | How much of the GPU's 16 GB of memory was used. *PyTorch peak* is the memory the model itself needed. |

**Why do these cards show 0 or "–" here?** The meters take a reading every quarter of a second (0.25 s),
and this one-photo job finished in 0.077 seconds, before the first reading. Upload **100 photos** and these cards show
real values.

**Note at the bottom of the dashboard:** the time to send the photos from your laptop over the internet is
**not** included. Only the server's own work is timed, so the CPU VM and the GPU VM are compared fairly, no
matter how fast your internet connection is.

---

## 4. Failed images (only if there were problems)

If some files could not be used, a red **Failed images** table lists each file and the reason:

| Reason | What it means |
|---|---|
| *Unsupported file format* | Only `.jpg`, `.jpeg` and `.png` are accepted. Images saved from Google are often `.webp`. |
| *The file content is not a valid JPEG or PNG image* | The file name says .jpg, but the file is something else |
| *File is larger than the 10 MB per-image limit* | Use a smaller photo |
| *Could not read image* / *corrupt or truncated* | The file is damaged or only partly downloaded |

The other photos in the same upload are still classified normally.

---

## 5. Why one photo is not a fair speed test

In the example, the GPU needed **68.73 ms** for one photo, which is only **14.5 images per second**. That looks
slow. In our full test, the same GPU did about **3 ms per photo**. Why the difference?

- **With one photo,** most of the GPU's thousands of cores have nothing to do, and the fixed start-up cost of
  each run is shared by just one photo.
- **With 100 photos and a bigger batch size,** all the cores are busy, and the start-up cost is shared by many
  photos.

**Batch size** is how many photos the model processes together in one go:

```
batch size 1   ->  100 photos = 100 trips to the model
batch size 32  ->  100 photos = 4 trips (32 + 32 + 32 + 4)
```

A GPU gets faster with bigger batches. A CPU hardly changes. Our measured results with all 100 photos:

| Batch size | CPU VM images/sec | GPU VM images/sec | GPU is faster by |
|---|---|---|---|
| 1 | 24 | 140 | about 6× |
| 8 | 25 | 269 | about 11× |
| 16 | 20 | 299 | about 15× |
| 32 | 17 | 306 | about 18× |

The **predicted categories are exactly the same** on both VMs. Only the time is different.

**For the real comparison:** upload **all 100 photos**, once with batch size 1 and once with batch size 32, on
each VM. Then compare the **Throughput** card.

---

## 6. The CSV report

**Download CSV report** gives a spreadsheet (open it in Excel) with one row per photo:

| Column | Meaning |
|---|---|
| `filename` | The photo's file name |
| `status` | `success` or `failed` |
| `predicted_label` | The model's answer (same as *Predicted category*) |
| `imagenet_class_index` | The category's number in the ImageNet list (0-999) |
| `confidence_percent` | How sure the model is |
| `top5` | The five best guesses with their confidence |
| `expected_category`, `expected_imagenet_label` | The correct answer, for the lab's own 100 photos only (empty for your own photos) |
| `top1_matches_expected` | `yes` if the model's first guess was right |
| `expected_in_top5` | `yes` if the right answer was anywhere in the top 5 |
| `preprocess_ms`, `inference_ms` | Time per photo, as in the table on the page |
| `batch_size`, `device` | The settings used (batch size, CPU or GPU) |
| `error` | Why the photo failed, if it did |

With the lab's 100 photos, the model got **95 out of 100** right with its first guess and **99 out of 100**
within its top 5. That accuracy is the same on the CPU VM and the GPU VM.

---

## 7. Record your results (student worksheet)

Upload all 100 photos to each VM and fill in the **Throughput** and **Total inference time** cards.

| VM | Batch size | Throughput (img/s) | Total inference time (s) | GPU utilisation (%) |
|---|---|---|---|---|
| CPU | 1 | | | n/a |
| CPU | 32 | | | n/a |
| GPU | 1 | | | |
| GPU | 32 | | | |

**GPU speed-up** = GPU throughput ÷ CPU throughput = ______ × at batch size 1, ______ × at batch size 32.

**Questions to discuss:**
1. Which step got much faster on the GPU: preprocessing or inference? Why?
2. Why does the GPU get faster with a bigger batch size, while the CPU does not?
3. Were the predictions different on the CPU VM and the GPU VM?
