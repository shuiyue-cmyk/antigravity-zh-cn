@echo off
setlocal
where py.exe >nul 2>&1
if errorlevel 1 (
    python -I -B -X utf8 "%~dp0antigravity_zh.py"
) else (
    py -3 -I -B -X utf8 "%~dp0antigravity_zh.py"
)
if errorlevel 1 echo Requires Python 3.10+ and the supported Windows build of Antigravity.
pause
