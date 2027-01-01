@echo off
if exist "%~dp0python\python.exe" (
    "%~dp0python\python.exe" "%~dp0sunucu.py" %*
    exit /b
)
where py >nul 2>&1
if %errorlevel%==0 (
    py -3 "%~dp0sunucu.py" %*
) else (
    python "%~dp0sunucu.py" %*
)
