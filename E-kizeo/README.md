# Kizeo to Dropbox Pipeline

Ce projet automatise l'exportation des formulaires Kizeo vers Dropbox. Il permet de sélectionner un formulaire via une interface web, d'exporter les données non lues en PDF et de les sauvegarder automatiquement sur Dropbox.

## 🚀 Fonctionnalités

1.  **Interface Web Moderne** : Une application fluide pour lister et rechercher vos formulaires Kizeo.
2.  **Barre de Recherche** : Filtrage instantané parmi des dizaines de formulaires par nom ou par ID.
3.  **Récupération Kizeo** : Export automatique des données non lues pour le formulaire sélectionné.
4.  **Stockage Dropbox** : Téléversement direct des PDF dans vos dossiers Dropbox.
5.  **Gestion Automatisée** : Marquage automatique des données comme lues après succès.

## 📋 Prérequis

- Python 3.10+
- Node.js & npm (pour le frontend)
- Un compte Kizeo Forms avec accès API.
- Une application Dropbox configurée.

## ⚙️ Installation

### Backend
1.  Créez un environnement virtuel et installez les dépendances :
    ```bash
    python -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt fastapi uvicorn
    ```
2.  Configurez votre fichier `.env` (basé sur `.env.example`).

### Frontend
1.  Allez dans le dossier `frontend` :
    ```bash
    cd frontend
    npm install
    ```

## 🏃 Utilisation

1.  **Lancez le serveur API (Backend)** :
    ```bash
    ./venv/bin/python server.py
    ```
2.  **Lancez l'interface web (Frontend)** :
    ```bash
    cd frontend
    npm run dev
    ```
3.  Ouvrez votre navigateur sur `http://localhost:5173`.

## 🤖 Export Automatique (Webhooks)

Pour que l'export se fasse dès la validation d'un formulaire :
1. Allez dans l'administration Kizeo Forms.
2. Allez dans les **Paramètres** de votre formulaire.
3. Onglet **Notifications** -> **Webhook**.
4. Ajoutez l'URL de votre serveur : `http://VOTRE_IP:8000/webhook`.
5. Choisissez la méthode **POST**.

## 📁 Structure du Projet

- `server.py` : Serveur FastAPI pour l'interface web.
- `main.py` : Logique principale du pipeline d'export.
- `services/` : Modules d'interaction avec Kizeo et Dropbox.
- `frontend/` : Application React (Vite).
