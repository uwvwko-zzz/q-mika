@echo off
setlocal
cd /d "%~dp0"
if exist "C:\ProgramData\anaconda3\pythonw.exe" (
  start "" "C:\ProgramData\anaconda3\pythonw.exe" "%~dp0pet.py"
) else (
  start "" pythonw.exe "%~dp0pet.py"
)
