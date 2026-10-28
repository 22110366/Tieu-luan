# -*- coding: utf-8 -*-
import sys
import psutil

sys.stdout.reconfigure(encoding='utf-8')

found = False
for p in psutil.process_iter(['pid', 'name', 'cmdline', 'create_time', 'cpu_percent', 'memory_info', 'status']):
    try:
        cmd = ' '.join(p.info['cmdline'] or [])
        if 'python' in p.info['name'].lower() and ('run_judge' in cmd or 'cut2' in cmd or 'stage_c' in cmd):
            found = True
            print(f"PID {p.info['pid']}: Status={p.info['status']} | RAM={p.info['memory_info'].rss / 1e6:.1f}MB | CMD={cmd}")
    except Exception as e:
        pass

if not found:
    print("[!] Không tìm thấy tiến trình Python nào đang chạy run_judge_cut2.py!")
