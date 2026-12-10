"""
monitor.py - samples CPU and (on the GPU VM) NVIDIA GPU utilisation in a
background thread while a classification job or benchmark is running.

CPU utilisation comes from psutil (system-wide, all cores = 100 %).
GPU utilisation and GPU memory come from `nvidia-smi`, which reports the
whole GPU (the same numbers you see when running nvidia-smi yourself).
"""
from __future__ import annotations

import shutil
import statistics
import subprocess
import threading
import time

import psutil

NVIDIA_SMI = shutil.which("nvidia-smi")


def query_gpu() -> dict | None:
    """Return current GPU stats from nvidia-smi, or None if unavailable."""
    if not NVIDIA_SMI:
        return None
    try:
        out = subprocess.run(
            [NVIDIA_SMI,
             "--query-gpu=utilization.gpu,memory.used,memory.total,name,driver_version,temperature.gpu,power.draw",
             "--format=csv,noheader,nounits", "-i", "0"],
            capture_output=True, text=True, timeout=5, check=True,
        ).stdout.strip().splitlines()[0]
        util, used, total, name, driver, temp, power = [x.strip() for x in out.split(",")]

        def num(v):
            try:
                return float(v)
            except ValueError:
                return None
        return {
            "gpu_util_percent": num(util),
            "gpu_mem_used_mb": num(used),
            "gpu_mem_total_mb": num(total),
            "gpu_name": name,
            "driver_version": driver,
            "temperature_c": num(temp),
            "power_w": num(power),
        }
    except (subprocess.SubprocessError, OSError, IndexError, ValueError):
        return None


def snapshot(include_gpu: bool) -> dict:
    vm = psutil.virtual_memory()
    data = {
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "ram_used_gb": round((vm.total - vm.available) / 2**30, 2),
        "ram_total_gb": round(vm.total / 2**30, 2),
    }
    if include_gpu:
        data["gpu"] = query_gpu()
    return data


class ResourceMonitor:
    """Usage:
        with ResourceMonitor(include_gpu=True) as mon:
            ... work ...
        print(mon.summary())
    """

    def __init__(self, include_gpu: bool, interval: float = 0.25):
        self.include_gpu = include_gpu
        self.interval = interval
        self.cpu: list[float] = []
        self.gpu_util: list[float] = []
        self.gpu_mem: list[float] = []
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        psutil.cpu_percent(interval=None)  # prime the counter
        while not self._stop.wait(self.interval):
            self.cpu.append(psutil.cpu_percent(interval=None))
            if self.include_gpu:
                g = query_gpu()
                if g:
                    if g["gpu_util_percent"] is not None:
                        self.gpu_util.append(g["gpu_util_percent"])
                    if g["gpu_mem_used_mb"] is not None:
                        self.gpu_mem.append(g["gpu_mem_used_mb"])

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._thread.join(timeout=5)
        # Very short jobs may finish before the first sample: take one now.
        if not self.cpu:
            self.cpu.append(psutil.cpu_percent(interval=None))
        return False

    @staticmethod
    def _avg(values):
        return round(statistics.fmean(values), 1) if values else None

    @staticmethod
    def _peak(values):
        return round(max(values), 1) if values else None

    def summary(self) -> dict:
        return {
            "cpu_util_avg_percent": self._avg(self.cpu),
            "cpu_util_peak_percent": self._peak(self.cpu),
            "gpu_util_avg_percent": self._avg(self.gpu_util),
            "gpu_util_peak_percent": self._peak(self.gpu_util),
            "gpu_mem_peak_mb": self._peak(self.gpu_mem),
            "monitor_samples": len(self.cpu),
        }
