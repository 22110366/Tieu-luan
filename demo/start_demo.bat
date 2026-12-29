@echo off
chcp 65001 >nul
echo ==============================================================================
echo   KHOI DONG WEB DEMO BAO VE TLCN - DUAL-MEMORY + RETRIEVAL GATING V3
echo   URL: http://127.0.0.1:8000  ^|  Che do chi doc: eval_mode = True
echo ==============================================================================
cd /d C:\ncTLCN
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8000"
python C:\ncTLCN\demo\backend\main.py
pause
