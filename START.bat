@echo off
rem Starts WarScope on Windows: double-click START.bat
rem Needs only Python 3.9 or newer. Keyring is bundled in vendor\, so nothing is installed.
rem Tries the py launcher, then python, then python3. The version check has no
rem parentheses (they would end the for block), and the Microsoft Store's stand-in
rem "python" fails it, so the next one is tried.

cd /d "%~dp0"

for %%P in ("py -3" "python" "python3") do (
    %%~P -c "import sys; assert sys.hexversion >= 0x3090000" >nul 2>&1 && (
        %%~P server.py
        goto end
    )
)

echo.
echo WarScope needs Python 3.9 or newer.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
echo then double-click START.bat again.

:end
pause
