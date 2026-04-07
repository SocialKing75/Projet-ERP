@echo off
echo =====================================================
echo   INSTALLATION NGROK EN SERVICE WINDOWS
echo =====================================================
echo.

:: Vérifier les droits admin
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERREUR] Lancez ce script en tant qu'Administrateur !
    pause
    exit /b 1
)

:: Créer le fichier de config ngrok
echo [1/3] Configuration de ngrok...
echo version: "2" > "%USERPROFILE%\.ngrok2\ngrok.yml"
echo tunnels: >> "%USERPROFILE%\.ngrok2\ngrok.yml"
echo   parasitis: >> "%USERPROFILE%\.ngrok2\ngrok.yml"
echo     proto: http >> "%USERPROFILE%\.ngrok2\ngrok.yml"
echo     addr: 3001 >> "%USERPROFILE%\.ngrok2\ngrok.yml"
echo     domain: effie-laughterless-deeanna.ngrok-free.dev >> "%USERPROFILE%\.ngrok2\ngrok.yml"

:: Télécharger NSSM (outil pour créer des services Windows)
echo [2/3] Telechargement de NSSM...
if not exist "nssm.exe" (
    powershell -Command "Invoke-WebRequest -Uri 'https://nssm.cc/release/nssm-2.24.zip' -OutFile 'nssm.zip'"
    powershell -Command "Expand-Archive -Path 'nssm.zip' -DestinationPath '.' -Force"
    copy "nssm-2.24\win64\nssm.exe" "nssm.exe"
    rmdir /s /q "nssm-2.24"
    del "nssm.zip"
)

:: Créer le service ngrok
echo [3/3] Creation du service ngrok...
nssm remove NgrokParasitis confirm 2>nul
nssm install NgrokParasitis ngrok start parasitis
nssm set NgrokParasitis AppDirectory "%~dp0"
nssm set NgrokParasitis Start SERVICE_AUTO_START
nssm start NgrokParasitis

echo.
echo =====================================================
echo   NGROK SERVICE INSTALLE !
echo =====================================================
echo.
echo Le tunnel ngrok demarre automatiquement avec Windows.
echo.
pause
