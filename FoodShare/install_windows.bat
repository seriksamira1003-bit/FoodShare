@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
echo FoodShare кітапханаларын орнату / Установка библиотек FoodShare
echo Интернет қажет. Бұл әрекет бұрынғы foodshare.db файлын өшірмейді.
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>nul
if errorlevel 1 goto try_python
py -3 -m venv .venv
if errorlevel 1 goto failed
goto install
:try_python
python -m venv .venv
if errorlevel 1 goto failed
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo.
echo Дайын / Готово. Енді start_windows.bat файлын ашыңыз.
pause
exit /b 0
:failed
echo.
echo Орнату аяқталмады / Установка не завершена.
echo Python 3.10 немесе жаңа нұсқасын, интернетті тексеріңіз.
echo Терезедегі қате хабарламасын сақтаңыз / Сохраните текст ошибки выше.
pause
exit /b 1
