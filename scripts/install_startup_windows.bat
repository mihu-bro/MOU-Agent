@echo off
REM MOU Wake Service — Windows Startup-এ যোগ করে
set ROOT=%~dp0..
set STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
set LINK=%STARTUP%\MOU_WakeService.bat

echo @echo off> "%LINK%"
echo cd /d "%ROOT%">> "%LINK%"
echo call .venv\Scripts\activate.bat 2^>nul>> "%LINK%"
echo python -m mou --service start>> "%LINK%"

echo.
echo ✓ Startup-এ যোগ হয়েছে:
echo   %LINK%
echo.
echo PC রিস্টার্টের পর service অটো স্টার্ট হবে।
echo ম্যানুয়াল: python -m mou --service start
pause
