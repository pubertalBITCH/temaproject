import psutil, os
my_pid = os.getpid()
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        cmd = ' '.join(p.info.get('cmdline') or [])
        if 'inquisitor_daemon.py' in cmd and p.info['pid'] != my_pid:
            print("Killing inquisitor PID:", p.info['pid'])
            p.kill()
    except Exception as e:
        print("Error killing:", e)
