@echo off
title J.A.R.V.I.S — Install
color 0B
echo.
echo  ================================================
echo    J.A.R.V.I.S  —  INSTALL AUTO-START
echo  ================================================
echo.

if not exist "Jarvis.exe" (
    echo  [ERROR] Jarvis.exe not found! Run BUILD_JARVIS.bat first.
    pause & exit /b 1
)

set "JARVIS=%~dp0Jarvis.exe"
set "CLAP=%~dp0ClapLauncher.exe"
set "RUN=HKCU\Software\Microsoft\Windows\CurrentVersion\Run"

echo  [1/3] Adding ClapLauncher to Windows startup...
if exist "%CLAP%" (
    reg add "%RUN%" /v "JarvisClapLauncher" /t REG_SZ /d "\"%CLAP%\"" /f >nul
    echo  [OK] ONE CLAP = Jarvis opens, every time PC starts.
) else (
    echo  [SKIP] ClapLauncher.exe not found.
)
echo.

echo  [2/3] Creating Desktop shortcut...
set "LNK=%USERPROFILE%\Desktop\Jarvis.lnk"
powershell -Command "$ws=New-Object -ComObject WScript.Shell;$s=$ws.CreateShortcut('%LNK%');$s.TargetPath='%JARVIS%';$s.Description='Jarvis AI';$s.Save()" >nul 2>&1
echo  [OK] Shortcut on Desktop.
echo.

echo  [3/3] Starting ClapLauncher silently...
if exist "%CLAP%" (
    taskkill /F /IM ClapLauncher.exe >nul 2>&1
    start "" "%CLAP%"
    echo  [OK] Clap detector running in background.
)
echo.

echo  ================================================
echo    INSTALLED! Launching Jarvis now...
echo    ENTER YOUR GROQ KEY ONCE — NEVER AGAIN!
echo  ================================================
start "" "%JARVIS%"
pause
