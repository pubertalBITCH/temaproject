import psutil

ports = {8765, 8045, 8090}
found = {}
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        conns = p.connections()
        for c in conns:
            if c.laddr and c.laddr.port in ports:
                port = c.laddr.port
                if port not in found:
                    found[port] = []
                found[port].append({
                    'pid': p.info['pid'],
                    'name': p.info['name'],
                    'cmdline': p.info.get('cmdline')
                })
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        pass

print("Port check results:")
for port, procs in found.items():
    print(f"Port {port}: {len(procs)} instance(s)")
    for proc in procs:
        print(f"  PID: {proc['pid']}, Name: {proc['name']}, Cmd: {' '.join(proc['cmdline'] or [])}")
