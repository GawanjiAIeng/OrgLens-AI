@echo off
cd /d "%~dp0"
echo Starting OrgLens AI at http://127.0.0.1:8000
py -3 server.py
pause
