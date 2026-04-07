@echo off
title Configuration demarrage automatique
echo.
echo =====================================================
echo   CONFIGURATION DEMARRAGE AUTOMATIQUE
echo =====================================================
echo.
echo Ce script va ajouter un raccourci dans le dossier
echo de demarrage de Windows.
echo.
echo Le serveur se lancera automatiquement a chaque
echo demarrage de Windows.
echo.
pause

:: Creer le raccourci dans le dossier de demarrage
set STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup
set SCRIPT_PATH=%~dp0DEMARRER.bat

echo.
echo Creation du raccourci...

:: Utiliser PowerShell pour creer le raccourci
powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%STARTUP%\Monday Email Automation.lnk'); $s.TargetPath = '%SCRIPT_PATH%'; $s.WorkingDirectory = '%~dp0'; $s.Save()"

if errorlevel 1 (
    echo ERREUR lors de la creation du raccourci.
    pause
    exit /b 1
)

echo.
echo =====================================================
echo   DEMARRAGE AUTOMATIC CONFIGURE !
echo =====================================================
echo.
echo Le serveur se lancera automatiquement au prochain
echo demarrage de Windows.
echo.
echo L'URL ngrok est FIXE : 
echo https://effie-laughterless-deeanna.ngrok-free.dev
echo.
pause
