import sys, os
import psutil
import socket

def _exterminatus_port(port: int) -> list[int]:
    purged: list[int] = []
    if sys.platform != 'win32':
        return purged
    my_pid = os.getpid()
    for conn in psutil.net_connections(kind='inet'):
        if conn.laddr and conn.laddr.port == port and conn.status == psutil.CONN_LISTEN:
            pid = conn.pid
            if pid and pid > 4 and pid != my_pid:
                try:
                    p = psutil.Process(pid)
                    p.kill()
                    purged.append(pid)
                except Exception:
                    pass
    return purged

print("Testing exterminatus on dummy port:")
print("Purged:", _exterminatus_port(9999))
