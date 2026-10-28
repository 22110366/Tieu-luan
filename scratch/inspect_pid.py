# -*- coding: utf-8 -*-
import sys
import psutil
import datetime

sys.stdout.reconfigure(encoding='utf-8')

pid = 35164
try:
    p = psutil.Process(pid)
    print(f"Process PID: {p.pid}")
    print(f"Status: {p.status()}")
    print(f"Created: {datetime.datetime.fromtimestamp(p.create_time()).isoformat()}")
    print(f"CPU Times: {p.cpu_times()}")
    print(f"Memory: {p.memory_info().rss / 1e6:.1f} MB")
    
    threads = p.threads()
    print(f"Thread count: {len(threads)}")
    for t in threads:
        print(f"  Thread ID {t.id}: user_time={t.user_time}, system_time={t.system_time}")
        
    conns = p.net_connections()
    print(f"Network connections ({len(conns)}):")
    for c in conns:
        print(f"  {c.laddr} -> {c.raddr} | status={c.status}")
        
except Exception as e:
    print(f"Error inspecting process: {e}")
