#!/bin/bash

# Configuration des chemins
APP_DIR="/home/name/Musique/F-MONDAY MAIL AUTOMATIQUE"
NODE_BIN="/home/name/.nvm/versions/node/v20.19.6/bin/node"
NGROK_BIN="/snap/bin/ngrok"

echo "====================================================="
echo "  MONDAY EMAIL AUTOMATION - PARASITIS (Service Mode)"
echo "====================================================="

cd "$APP_DIR"

# Arrêter les anciens processus
pkill -f "node src/server.js" 2>/dev/null

# Démarrer le serveur Node.js en arrière-plan
echo "Démarrage du serveur..."
$NODE_BIN src/server.js &
SERVER_PID=$!

# Attendre que le serveur démarre
sleep 3

# Vérifier que le serveur a démarré
if ! kill -0 $SERVER_PID 2>/dev/null; then
    echo "[ERREUR] Le serveur n'a pas démarré"
    exit 1
fi

echo "Démarrage de ngrok..."
# Démarrer ngrok
$NGROK_BIN http --domain=effie-laughterless-deeanna.ngrok-free.dev 3001

# Si ngrok se ferme, arrêter le serveur
kill $SERVER_PID 2>/dev/null
