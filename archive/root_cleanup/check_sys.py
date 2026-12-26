import psutil
print("CPU:", psutil.cpu_percent(interval=1))
print("RAM:", psutil.virtual_memory())
print("Disk C:", psutil.disk_usage("C:"))
print("\nTop 15 processes by memory:")
procs = []
for p in psutil.process_iter(['pid', 'name', 'memory_info', 'cpu_percent']):
    try:
        procs.append(p.info)
    except Exception:
        pass
procs.sort(key=lambda x: x['memory_info'].rss if x['memory_info'] else 0, reverse=True)
for p in procs[:15]:
    rss_mb = (p['memory_info'].rss / (1024*1024)) if p['memory_info'] else 0
    print(f"PID: {p['pid']}, Name: {p['name']}, RSS: {rss_mb:.1f} MB, CPU%: {p['cpu_percent']}")
