@echo off
echo =====================================================
echo   PARASITIS - Demarrage Serveur + Ngrok
echo =====================================================

cd /d "%~dp0"

:: Arrêter les anciens processus
taskkill /f /im ngrok.exe 2>nul
pm2 delete parasitis-email 2>nul

:: Démarrer le serveur avec PM2
echo [1/2] Demarrage du serveur...
call pm2 start src/server.js --name "parasitis-email"

:: Attendre 3 secondes
timeout /t 3 /nobreak >nul

:: Démarrer ngrok
echo [2/2] Demarrage de ngrok...
echo.
echo =====================================================
echo   URL WEBHOOK MONDAY (fixe) :
echo   https://effie-laughterless-deeanna.ngrok-free.dev/webhook
echo =====================================================
echo.
echo Laissez cette fenetre ouverte pour maintenir ngrok actif.
echo.

ngrok http --domain=effie-laughterless-deeanna.ngrok-free.dev 3001
