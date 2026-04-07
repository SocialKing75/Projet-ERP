@echo off
title Monday Email Automation - Parasitis
color 0A

echo.
echo =====================================================
echo   MONDAY EMAIL AUTOMATION - PARASITIS
echo =====================================================
echo.

:: Verifier si ngrok existe
if not exist "ngrok.exe" (
    echo [ERREUR] ngrok.exe non trouve !
    echo.
    echo Telechargez ngrok depuis : https://ngrok.com/download
    echo Placez ngrok.exe dans ce dossier.
    echo.
    pause
    exit /b 1
)

:: Demarrer le serveur Node.js en arriere-plan
echo [1/2] Demarrage du serveur...
cd ..
start /B cmd /c "node src/server.js"

:: Attendre que le serveur demarre
timeout /t 3 /nobreak > nul

:: Demarrer ngrok avec domaine statique
echo [2/2] Demarrage de ngrok...
echo.
echo =====================================================
echo   URL WEBHOOK MONDAY (fixe) :
echo   https://effie-laughterless-deeanna.ngrok-free.dev/webhook
echo =====================================================
echo.

ngrok http --domain=effie-laughterless-deeanna.ngrok-free.dev 3001

:: Si ngrok se ferme, arreter le serveur
taskkill /f /im node.exe > nul 2>&1
