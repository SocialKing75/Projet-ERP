@echo off
title Monday Email Automation - Desinstallation
echo.
echo =====================================================
echo   MONDAY EMAIL AUTOMATION - DESINSTALLATION
echo =====================================================
echo.
echo Ce script va desinstaller le service Windows.
echo.
echo IMPORTANT: Ce script doit etre execute en tant qu'administrateur !
echo.
pause

echo.
echo Desinstallation du service...
call npm run uninstall-service

echo.
echo =====================================================
echo   Desinstallation terminee !
echo =====================================================
echo.
pause
