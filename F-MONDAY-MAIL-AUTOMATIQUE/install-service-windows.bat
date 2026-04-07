@echo off
echo =====================================================
echo   INSTALLATION SERVICE WINDOWS - PARASITIS
echo =====================================================
echo.

:: Vérifier les droits admin
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERREUR] Lancez ce script en tant qu'Administrateur !
    echo Clic droit ^> Executer en tant qu'administrateur
    pause
    exit /b 1
)

:: Installer PM2 globalement
echo [1/4] Installation de PM2...
call npm install -g pm2
call npm install -g pm2-windows-startup

:: Configurer PM2 pour démarrer avec Windows
echo [2/4] Configuration du démarrage automatique...
call pm2-startup install

:: Démarrer l'application
echo [3/4] Démarrage de l'application...
cd /d "%~dp0"
call pm2 start src/server.js --name "parasitis-email"

:: Sauvegarder la configuration
echo [4/4] Sauvegarde de la configuration...
call pm2 save

echo.
echo =====================================================
echo   INSTALLATION TERMINEE !
echo =====================================================
echo.
echo Le serveur démarre automatiquement avec Windows.
echo.
echo Commandes utiles:
echo   pm2 status          - Voir l'état du service
echo   pm2 logs            - Voir les logs en temps réel
echo   pm2 restart all     - Redémarrer le service
echo   pm2 stop all        - Arrêter le service
echo.
pause
