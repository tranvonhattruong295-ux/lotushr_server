@echo off
cd /d "%~dp0"
C:\Users\VICTUS\AppData\Local\Python\bin\python.exe -m uvicorn app.main:app --reload --port 8000
pause
