@echo off
setlocal
set "RIPPLE_PY=%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe"
if exist "%RIPPLE_PY%" (
    start "" "%RIPPLE_PY%" "%~dp0app.py"
) else (
    where pyw.exe >nul 2>&1 && start "" pyw.exe -3 "%~dp0app.py"
    if errorlevel 1 echo Python 3.13 com Tkinter precisa estar instalado.
)
