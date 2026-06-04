"""Kill all Neuro SAN / nsflow processes holding financial advisor ports."""
import psutil, os, sys, time

MY_PID = os.getpid()
killed = []

targets = []
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        if p.pid == MY_PID:
            continue
        name = (p.info['name'] or '').lower()
        cmd  = ' '.join(p.info['cmdline'] or [])
        if 'python' in name and any(k in cmd for k in ['neuro_san', 'server_main_loop', 'nsflow', 'uvicorn', 'run.py']):
            targets.append((p.pid, cmd[:80]))
    except Exception:
        pass

for pid, cmd in targets:
    try:
        psutil.Process(pid).kill()
        print(f"Killed PID {pid}: {cmd}")
        killed.append(pid)
    except Exception as e:
        print(f"Could not kill PID {pid}: {e}")

time.sleep(2)

# Verify ports
for port in [9080, 4174, 4175]:
    conns = [c for c in psutil.net_connections() if c.laddr.port == port and c.status == 'LISTEN']
    status = f"IN USE by PID {conns[0].pid}" if conns else "FREE"
    print(f"Port {port}: {status}")

print(f"\nDone. Killed {len(killed)} processes.")
