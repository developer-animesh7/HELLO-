"""
Resource monitoring and optimization utilities
"""
import gc
import logging
import psutil
import torch
from typing import Dict, Any

logger = logging.getLogger(__name__)


def get_memory_usage() -> Dict[str, float]:
    """Get current memory usage statistics"""
    process = psutil.Process()
    memory_info = process.memory_info()
    
    return {
        "rss_mb": round(memory_info.rss / 1024 / 1024, 2),  # Resident Set Size
        "vms_mb": round(memory_info.vms / 1024 / 1024, 2),  # Virtual Memory Size
        "percent": round(process.memory_percent(), 2)
    }


def get_cpu_usage() -> float:
    """Get current CPU usage percentage"""
    process = psutil.Process()
    return round(process.cpu_percent(interval=0.1), 2)


def force_cleanup():
    """Force garbage collection and clear caches"""
    # Collect garbage
    collected = gc.collect()
    
    # Clear PyTorch cache if available
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    
    logger.info(f"Forced cleanup: collected {collected} objects")
    return collected


def get_system_stats() -> Dict[str, Any]:
    """Get comprehensive system statistics"""
    memory = get_memory_usage()
    cpu = get_cpu_usage()
    
    # System-wide stats
    system_memory = psutil.virtual_memory()
    system_cpu = psutil.cpu_percent(interval=0.1)
    
    return {
        "process": {
            "memory_mb": memory["rss_mb"],
            "memory_percent": memory["percent"],
            "cpu_percent": cpu
        },
        "system": {
            "memory_total_gb": round(system_memory.total / 1024 / 1024 / 1024, 2),
            "memory_available_gb": round(system_memory.available / 1024 / 1024 / 1024, 2),
            "memory_percent": system_memory.percent,
            "cpu_percent": system_cpu
        }
    }


def check_resource_limits(max_memory_mb: int = 2048, max_cpu_percent: float = 80.0) -> Dict[str, bool]:
    """Check if resource usage exceeds limits"""
    memory = get_memory_usage()
    cpu = get_cpu_usage()
    
    return {
        "memory_ok": memory["rss_mb"] < max_memory_mb,
        "cpu_ok": cpu < max_cpu_percent,
        "current_memory_mb": memory["rss_mb"],
        "current_cpu_percent": cpu
    }


def log_resource_usage(operation: str = ""):
    """Log current resource usage with optional operation label"""
    stats = get_system_stats()
    
    msg = f"[RESOURCE] {operation + ': ' if operation else ''}"
    msg += f"Process: {stats['process']['memory_mb']}MB ({stats['process']['cpu_percent']}% CPU), "
    msg += f"System: {stats['system']['memory_percent']}% RAM, {stats['system']['cpu_percent']}% CPU"
    
    logger.info(msg)
    return stats


# Decorator for monitoring function resource usage
def monitor_resources(operation_name: str):
    """Decorator to monitor resource usage of a function"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Log before
            logger.info(f"[START] {operation_name}")
            before = get_memory_usage()
            
            # Execute
            result = func(*args, **kwargs)
            
            # Log after
            after = get_memory_usage()
            delta = after["rss_mb"] - before["rss_mb"]
            logger.info(f"[END] {operation_name} - Memory delta: {delta:+.2f}MB")
            
            return result
        return wrapper
    return decorator
