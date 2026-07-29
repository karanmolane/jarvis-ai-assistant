@echo off
title J.A.R.V.I.S — Build
color 0B
echo.
echo  ================================================
echo    J.A.R.V.I.S  FINAL  —  Building now...
echo  ================================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  [ERROR] Python not found!
    echo  Download: https://www.python.org/downloads/
    echo  CHECK "Add Python to PATH"!
    pause & exit /b 1
)
echo  [OK] Python found.
echo.

echo  [1/5] Upgrading pip...
python -m pip install --upgrade pip --quiet
echo.

echo  [2/5] Installing packages...
pip install requests SpeechRecognition pyinstaller --quiet
echo  [OK] Done.
echo.

echo  [3/5] Installing PyAudio...
pip install pyaudio --quiet
if %errorlevel% neq 0 (
    pip install pipwin --quiet && pipwin install pyaudio
)
echo  [OK] PyAudio done.
echo.

echo  [4/5] Building Jarvis.exe...
python -m PyInstaller --onefile --windowed --name "Jarvis" ^
  --hidden-import=speech_recognition ^
  --hidden-import=pyaudio ^
  --hidden-import=winreg ^
  jarvis.py
if %errorlevel% neq 0 (
    echo  [ERROR] Build failed.
    pause & exit /b 1
)
echo  [OK] Jarvis.exe built!
echo.

echo  [5/5] Building ClapLauncher.exe...
python -m PyInstaller --onefile --noconsole --name "ClapLauncher" ^
  --hidden-import=pyaudio ^
  clap_launcher.pyw
echo  [OK] Done.
echo.

echo  Copying files...
copy /Y dist\Jarvis.exe Jarvis.exe >nul 2>&1
copy /Y dist\ClapLauncher.exe ClapLauncher.exe >nul 2>&1
rmdir /S /Q build >nul 2>&1 & rmdir /S /Q dist >nul 2>&1
del /Q Jarvis.spec >nul 2>&1 & del /Q ClapLauncher.spec >nul 2>&1
echo.
echo  ================================================
echo    BUILD COMPLETE! Now run INSTALL_AUTOSTART.bat
echo  ================================================
pause
