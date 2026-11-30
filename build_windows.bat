@echo off
cd /d "%~dp0"

if not exist venv\Scripts\python.exe py -m venv venv
call venv\Scripts\activate.bat
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --clean --onedir --add-data "templates;templates" --name LaplaceSharpen app.py
pause
