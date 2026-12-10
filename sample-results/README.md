# Sample results (NOT Azure)

`local-laptop-cpu-test/` holds one real run of `cpu-vm/benchmark.py`. It ran on the developer's Windows laptop
CPU (Intel, 12 logical cores, PyTorch 2.5.1+cpu) while the project was being built and tested.

It is here only to show the format of `benchmark-results.csv`, `predictions.csv`, `performance-summary.txt` and
`benchmark.json`.

* It is **not** a measurement of the Azure CPU VM or the Azure GPU VM.
* No GPU results are included, because no NVIDIA GPU was available while the project was built.
* Lab results must come from your own runs on the Azure VMs.
