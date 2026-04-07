@echo off
title Monday Email Automation - Installation
color 0B
echo.
echo =====================================================
echo   MONDAY EMAIL AUTOMATION - INSTALLATION
echo   Parasitis
echo =====================================================
echo.
echo Ce script va installer les dependances Node.js
echo.
pause

echo.
echo Installation des dependances npm...
call npm install
if errorlevel 1 (
    echo.
    echo ERREUR: L'installation a echoue.
    echo Verifiez que Node.js est installe : https://nodejs.org
    pause
    exit /b 1
)

echo.
echo =====================================================
echo   INSTALLATION TERMINEE !
echo =====================================================
echo.
echo Prochaines etapes :
echo.
echo 1. Telechargez ngrok : https://ngrok.com/download
echo 2. Placez ngrok.exe dans ce dossier
echo 3. Double-cliquez sur DEMARRER.bat
echo 4. Copiez l'URL ngrok dans Monday.com
echo.
pause
