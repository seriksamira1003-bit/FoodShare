@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto need_install
".venv\Scripts\python.exe" main.py
if errorlevel 1 pause
exit /b
:need_install
echo Алдымен install_windows.bat файлын ашыңыз.
echo Сначала запустите install_windows.bat. Затем повторите запуск.
pause
exit /b 1
