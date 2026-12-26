import psutil

ports = {8765, 8045, 8090}
found = {}
for conn in psutil.net_connections(kind='inet'):
    if conn.laddr and conn.laddr.port in ports and conn.status == psutil.CONN_LISTEN:
        port = conn.laddr.port
        pid = conn.pid
        if port not in found:
            found[port] = set()
        if pid:
            found[port].add(pid)

print("Listening ports check:")
for port, pids in found.items():
    print(f"Port {port}: PIDs {pids}")
    for pid in pids:
        try:
            p = psutil.Process(pid)
            print(f"  PID {pid}: Name={p.name()}, Cmd={' '.join(p.cmdline())}")
        except Exception as e:
            print(f"  PID {pid}: Error {e}")
