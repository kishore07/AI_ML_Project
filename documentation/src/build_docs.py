#!/usr/bin/env python3
"""
build_docs.py - regenerate the diagrams and the four Word documents.

  pip install python-docx matplotlib
  python documentation/src/build_docs.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import doc_ai_fundamentals  # noqa: E402
import doc_lab_guide  # noqa: E402
import doc_portal_setup  # noqa: E402
import doc_vm_setup  # noqa: E402
import make_diagrams  # noqa: E402

OUT = HERE.parent

if __name__ == "__main__":
    for fn in (make_diagrams.architecture, make_diagrams.ai_hierarchy, make_diagrams.cpu_vs_gpu,
               make_diagrams.neural_network, make_diagrams.inference_pipeline,
               make_diagrams.training_vs_inference, make_diagrams.matrix_parallel,
               make_diagrams.access_flow, make_diagrams.software_stack):
        fn()
    doc_ai_fundamentals.build(OUT / "AI-Fundamentals.docx")
    doc_vm_setup.build(OUT / "Azure-VM-Setup.docx")
    doc_portal_setup.build(OUT / "Azure-Portal-VM-Setup.docx")
    doc_lab_guide.build(OUT / "CPU-GPU-Comparison-Lab.docx")
    for name in ("AI-Fundamentals.docx", "Azure-VM-Setup.docx", "Azure-Portal-VM-Setup.docx", "CPU-GPU-Comparison-Lab.docx", "Architecture.png"):
        print("written:", OUT / name)
