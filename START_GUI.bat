@echo off
cd /d "%~dp0"
py -3.13 -m scripts.launch_gui
if errorlevel 1 pause
