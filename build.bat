@echo off
setlocal
title Build EXE - Mediatheque yt-dlp

REM ============================================================
REM CONFIGURATION
REM Change this value to the name of your main Python file.
set "APP=yt-dlp-ui.py"
set "EXE_NAME=Youtube Downloader"
REM ============================================================

cd /d "%~dp0"

echo.
echo ==========================================
echo       BUILD EXE - %EXE_NAME%
echo ==========================================
echo.

if not exist "%APP%" (
    echo [ERREUR] Le fichier "%APP%" est introuvable.
    echo Modifie la variable APP au debut de ce fichier .bat
    echo pour mettre le nom exact de ton script Python.
    pause
    exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
    echo [ERREUR] Python est introuvable dans le PATH.
    echo Installe Python ou ajoute-le au PATH.
    pause
    exit /b 1
)

echo [1/4] Mise a jour de pip...
python -m pip install --upgrade pip
if errorlevel 1 goto :error

echo.
echo [2/4] Installation des dependances du projet...
if exist "requirements.txt" (
    python -m pip install -r requirements.txt
    if errorlevel 1 goto :error
) else (
    python -m pip install customtkinter Pillow yt-dlp
    if errorlevel 1 goto :error
)

echo.
echo [3/4] Installation de PyInstaller...
python -m pip install --upgrade pyinstaller
if errorlevel 1 goto :error

echo.
echo [4/4] Creation de l'executable...
python -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name "%EXE_NAME%" ^
    --collect-all customtkinter ^
    --collect-all yt_dlp ^
    --hidden-import=PIL ^
    "%APP%"

if errorlevel 1 goto :error

echo.
echo ==========================================
echo BUILD TERMINE AVEC SUCCES !
echo Executable : dist\%EXE_NAME%.exe
echo ==========================================
echo.
pause
exit /b 0

:error
echo.
echo [ERREUR] Le build a echoue. Lis les messages ci-dessus.
pause
exit /b 1
