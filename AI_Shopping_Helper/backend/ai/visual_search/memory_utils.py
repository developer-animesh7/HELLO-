"""Lightweight memory logging utilities for diagnostics.

Uses psutil (already listed in requirements) to report process and system memory.
"""
from __future__ import annotations
import psutil
import os
import logging

logger = logging.getLogger(__name__)


def get_process_memory_mb() -> float:
    p = psutil.Process(os.getpid())
    mem = p.memory_info().rss / (1024 * 1024)
    return mem


def get_system_memory() -> dict:
    vm = psutil.virtual_memory()
    return {
        "total_mb": vm.total / (1024 * 1024),
        "available_mb": vm.available / (1024 * 1024),
        "used_mb": vm.used / (1024 * 1024),
        "percent": vm.percent,
    }


def log_memory(prefix: str = ""):
    try:
        proc_mb = get_process_memory_mb()
        sys_mem = get_system_memory()
        logger.info(
            f"{prefix} Mem: proc={proc_mb:.1f}MB used={sys_mem['used_mb']:.1f}MB avail={sys_mem['available_mb']:.1f}MB ({sys_mem['percent']}%)"
        )
    except Exception:
        logger.debug("Memory logging failed", exc_info=True)
