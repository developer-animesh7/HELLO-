"""
PHASE 1: Real-time CPU & RAM Monitoring
Monitors server performance to verify optimizations
"""
import psutil
import time
import subprocess
import sys

print("=" * 70)
print("PHASE 1: RESOURCE MONITOR")
print("=" * 70)
print("\nSearching for uvicorn process...")

# Find uvicorn process
uvicorn_pid = None
for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if proc.info['cmdline'] and 'uvicorn' in ' '.join(proc.info['cmdline']):
            uvicorn_pid = proc.info['pid']
            print(f"Found uvicorn PID: {uvicorn_pid}")
            break
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass

if not uvicorn_pid:
    print("\n⚠️  Server not running. Start it with:")
    print("    .\\start_server_optimized.ps1")
    sys.exit(1)

process = psutil.Process(uvicorn_pid)

print(f"\n{'Time':<12} {'CPU %':<10} {'RAM (MB)':<12} {'Threads':<10} Status")
print("-" * 70)

try:
    baseline_ram = None
    max_ram = 0
    max_cpu = 0
    
    while True:
        # Get metrics
        cpu_percent = process.cpu_percent(interval=1)
        mem_info = process.memory_info()
        ram_mb = mem_info.rss / 1024 / 1024
        threads = process.num_threads()
        
        if baseline_ram is None:
            baseline_ram = ram_mb
        
        max_ram = max(max_ram, ram_mb)
        max_cpu = max(max_cpu, cpu_percent)
        
        # Status indicators
        status = []
        if ram_mb > baseline_ram + 200:
            status.append("⚠️ RAM+200MB")
        if cpu_percent > 80:
            status.append("🔥 CPU HOT")
        if not status:
            status.append("✅ OK")
        
        current_time = time.strftime("%H:%M:%S")
        print(f"{current_time:<12} {cpu_percent:>6.1f}%   {ram_mb:>8.1f} MB   {threads:<10} {' '.join(status)}")
        
        time.sleep(2)
        
except KeyboardInterrupt:
    print("\n" + "=" * 70)
    print("MONITORING SUMMARY")
    print("=" * 70)
    print(f"Baseline RAM: {baseline_ram:.1f} MB")
    print(f"Max RAM: {max_ram:.1f} MB (+{max_ram - baseline_ram:.1f} MB)")
    print(f"Max CPU: {max_cpu:.1f}%")
    print("\n✅ Stop monitoring (Ctrl+C pressed)")
    print("=" * 70)
