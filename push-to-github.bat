@echo off
setlocal enabledelayedexpansion
REM ============================================================
REM   Speech-to-Text — one-click GitHub push
REM   Run this AFTER creating an empty repo on github.com
REM   Place this file in the same folder as README.md / app/
REM ============================================================

echo.
echo ============================================================
echo   Speech-to-Text — Push to GitHub
echo ============================================================
echo.
echo BEFORE you continue, make sure you have:
echo   1. Created a NEW EMPTY private repo on github.com
echo      (do NOT tick "Add a README" when creating it)
echo   2. Your GitHub username and password / Personal Access Token ready
echo.
echo Your repo URL will look like:
echo   https://github.com/YOUR_USERNAME/speech-to-text.git
echo.

set /p REPO_URL="Paste your repo URL here then press Enter: "

if "%REPO_URL%"=="" (
    echo [ERROR] No URL entered. Run the script again and paste your repo URL.
    pause
    exit /b 1
)

REM Check git is installed
where git >nul 2>&1
if errorlevel 1 (
    echo.
    echo [ERROR] Git is not installed.
    echo         Download from: https://git-scm.com/download/win
    echo         Install with default options, then run this script again.
    pause
    exit /b 1
)

echo.
echo Setting up git repository...

REM Set git identity (required for first commit)
git config --global user.email "corcoran.liam@gmail.com"
git config --global user.name "Liam Corcoran"

REM Init repo in the current folder
git init
if errorlevel 1 ( echo [ERROR] git init failed. & pause & exit /b 1 )

REM Rename branch to main (GitHub default)
git branch -M main

REM Stage all files (.gitignore will exclude Key.txt and config.json)
git add .
if errorlevel 1 ( echo [ERROR] git add failed. & pause & exit /b 1 )

REM First commit (skip gracefully if already committed)
git commit -m "Initial commit — Speech-to-Text v0.2 (tray, indicator, settings, GitHub Actions)"
if errorlevel 1 (
    echo Note: nothing new to commit, continuing with push...
)

REM Add remote (update URL if remote already exists)
git remote remove origin 2>nul
git remote add origin %REPO_URL%
if errorlevel 1 ( echo [ERROR] git remote add failed. & pause & exit /b 1 )

REM Push — Git will prompt for your username + password/token
echo.
echo Pushing to GitHub...
echo (Git will ask for your username and password/Personal Access Token)
echo If you use two-factor auth, use a Personal Access Token as your password.
echo Get one at: github.com/settings/tokens (needs "repo" scope)
echo.
git push -u origin main

if errorlevel 1 (
    echo.
    echo [ERROR] Push failed.
    echo.
    echo Common fixes:
    echo   - Wrong URL? Run: git remote set-url origin YOUR_CORRECT_URL
    echo     then run:        git push -u origin main
    echo   - Using 2FA? Use a Personal Access Token as your password.
    echo     Get one at: github.com/settings/tokens (tick "repo" scope)
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   SUCCESS! Your code is now on GitHub.
echo.
echo   GitHub Actions will now build your .exe automatically.
echo   Check progress: %REPO_URL% (Actions tab)
echo.
echo   Every time you push changes, a new .exe is built.
echo   Download it from: Actions tab - Artifacts
echo ============================================================
echo.
pause
endlocal
