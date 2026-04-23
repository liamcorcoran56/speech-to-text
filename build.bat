@echo off
setlocal
REM ============================================================
REM   Speech-to-Text — build script (Phase 2)
REM   Run this on any Windows PC with Python 3.11+ installed.
REM   Produces:  dist\SpeechToText.exe   (single-file, portable)
REM   NOTE: --noconsole means no terminal window when running.
REM         Errors are logged to speech_to_text.log next to the .exe.
REM ============================================================

echo.
echo === Speech-to-Text build (Phase 2) ===
echo.

REM 1. Check Python
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not on PATH.
    echo         Install Python 3.11+ from https://www.python.org/downloads/
    echo         During install, TICK "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%I in ('python --version 2^>^&1') do set PYVER=%%I
echo Found Python %PYVER%

REM 2. Create / reuse virtual environment
if not exist "venv\Scripts\activate.bat" (
    echo.
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

call venv\Scripts\activate.bat

REM 3. Install dependencies
echo.
echo Installing dependencies (this may take a minute the first time)...
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Dependency install failed.
    pause
    exit /b 1
)

REM 4. Clean old build artifacts
if exist build rmdir /s /q build
if exist dist  rmdir /s /q dist
if exist SpeechToText.spec del /q SpeechToText.spec

REM 5. Run PyInstaller
echo.
echo Building SpeechToText.exe with PyInstaller...
pyinstaller --onefile --noconsole ^
    --name SpeechToText ^
    --collect-submodules pynput ^
    --collect-submodules pystray ^
    --collect-submodules PIL ^
    --hidden-import=win32clipboard ^
    --hidden-import=win32con ^
    --hidden-import=win32api ^
    --hidden-import=sounddevice ^
    --hidden-import=soundfile ^
    --hidden-import=pystray._win32 ^
    --hidden-import=PIL._imagingtk ^
    --clean -y ^
    app\main.py

if errorlevel 1 (
    echo [ERROR] PyInstaller failed.
    pause
    exit /b 1
)

REM 6. Done
echo.
echo ============================================================
echo   BUILD COMPLETE
echo.
echo   Your .exe:  %CD%\dist\SpeechToText.exe
echo.
echo   NEXT STEPS:
echo     1. Copy dist\SpeechToText.exe and Key.txt to a new
echo        folder (e.g. a USB stick or your work PC)
echo     2. Double-click SpeechToText.exe to launch
echo     3. A microphone icon appears in your system tray
echo     4. Hold Right Ctrl to record, release to paste
echo     5. Or tap Ctrl+Alt+D to toggle on/off
echo     6. Right-click the tray icon for Settings and Dictionary
echo.
echo   If anything goes wrong, check speech_to_text.log
echo   in the same folder as the .exe.
echo ============================================================
echo.
pause
endlocal
