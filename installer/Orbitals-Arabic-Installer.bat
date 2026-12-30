@echo off
chcp 65001 >nul
if not exist "%~dp0gui.ps1" goto :extract
if not exist "%~dp0core.ps1" goto :extract
if "%~1"=="" (
  start "" /b powershell.exe -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy Bypass -File "%~dp0gui.ps1"
) else (
  start "" /b powershell.exe -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy Bypass -File "%~dp0gui.ps1" -Game "%~1"
)
exit /b 0
:extract
powershell.exe -NoProfile -STA -WindowStyle Hidden -Command "Add-Type -AssemblyName PresentationFramework; [System.Windows.MessageBox]::Show('يرجى فك ضغط ملف ZIP بالكامل أولًا، ثم تشغيل المثبّت من المجلد المستخرج.' + [Environment]::NewLine + [Environment]::NewLine + 'Please extract the entire ZIP archive first, then run the installer from the extracted folder.', 'Orbitals Arabic', 'OK', 'Warning') | Out-Null"
exit /b 5
