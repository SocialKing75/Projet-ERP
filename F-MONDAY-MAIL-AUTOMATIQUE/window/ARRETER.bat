@echo off
title Arret du serveur
echo.
echo Arret du serveur Monday Email Automation...
echo.

taskkill /f /im node.exe > nul 2>&1
taskkill /f /im ngrok.exe > nul 2>&1

echo Serveur arrete.
echo.
pause
