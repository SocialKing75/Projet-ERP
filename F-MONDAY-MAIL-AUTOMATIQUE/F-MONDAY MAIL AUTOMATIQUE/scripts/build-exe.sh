#!/bin/bash

# Script pour générer l'exécutable Windows du logiciel
# Nécessite 'pkg' (installé via npm install -D pkg)

mkdir -p dist

echo "====================================================="
echo "  GENERATION DE L'EXECUTABLE WINDOWS (pkg)"
echo "====================================================="

# Nettoyer
rm -f dist/*.exe

# Builder avec pkg
# -t node18-win-x64 : Cible Windows 64 bits avec Node 18
./node_modules/.bin/pkg . --targets node18-win-x64 --output dist/monday-automation.exe

if [ $? -eq 0 ]; then
    echo ""
    echo "====================================================="
    echo "  SUCCES : Exécutable généré dans le dossier 'dist/'"
    echo "  Fichier : dist/monday-automation.exe"
    echo "====================================================="
    echo ""
    echo "Note : Pour Windows, placez 'ngrok.exe' à côté de cet exécutable"
    echo "si vous ne voulez pas l'installer sur le système."
else
    echo ""
    echo "====================================================="
    echo "  ERREUR : La génération de l'exécutable a échoué."
    echo "====================================================="
    exit 1
fi
