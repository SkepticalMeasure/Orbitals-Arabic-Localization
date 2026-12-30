@echo off
chcp 65001 >nul
if not exist "%~dp0core.ps1" goto :extract
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0core.ps1" -Mode uninstall -Game "%~1"
set r=%errorlevel%
if not defined NOPAUSE pause
exit /b %r%
:extract
echo يرجى فك ضغط ملف ZIP بالكامل أولًا، ثم تشغيل المثبّت من المجلد المستخرج.
echo Please extract the entire ZIP archive first, then run the installer from the extracted folder.
if not defined NOPAUSE pause
exit /b 5
