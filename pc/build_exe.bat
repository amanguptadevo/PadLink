@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt pyinstaller
py -m PyInstaller --onefile --noconsole --name PadLink --collect-all vgamepad --add-data "icon.png;." padlink_pc.py
echo Your program is dist\PadLink.exe
pause
