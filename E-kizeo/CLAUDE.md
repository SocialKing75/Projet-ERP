# E-Kizeo - Documentation Projet

## Objectif
Application Python/FastAPI qui exporte automatiquement les formulaires Kizeo Forms en PDF et les upload vers Dropbox. Inclut une interface React pour gérer les exports manuellement.

## Architecture

```
/
├── main.py                    # Pipeline principal d'export
├── server.py                  # API FastAPI (port 8000)
├── config.py                  # Configuration Pydantic
├── services/
│   ├── kizeo_service.py       # Client API Kizeo Forms v3
│   └── dropbox_service.py     # Client Dropbox upload
├── frontend/                  # Interface React/Vite
│   ├── src/
│   │   ├── App.jsx            # Application principale
│   │   └── main.jsx           # Point d'entrée
│   └── package.json
├── .env                       # Configuration (secrets)
├── requirements.txt           # Dépendances Python
└── venv/                      # Environnement virtuel
```

## Flux de données

1. **Kizeo Forms** contient des formulaires remplis par les utilisateurs terrain
2. **kizeo_service** récupère les données non lues via l'API REST v3
3. **main.py** exporte chaque entrée en PDF (template Word ou standard)
4. **dropbox_service** upload le PDF vers le dossier configuré
5. **kizeo_service** marque l'entrée comme "lue" dans Kizeo
6. **Frontend React** permet de déclencher des exports manuellement

## Routes API (FastAPI)

| Route | Méthode | Description |
|-------|---------|-------------|
| `/webhook` | POST | Webhook Kizeo (form_id, data_id) |
| `/forms` | GET | Liste tous les formulaires |
| `/forms/{form_id}` | GET | Détails d'un formulaire |
| `/forms/{form_id}/data` | GET | Données d'un formulaire |
| `/forms/{form_id}/exports` | GET | Templates d'export disponibles |
| `/users` | GET | Liste des utilisateurs Kizeo |
| `/stats` | GET | Statistiques (nb forms, users) |
| `/export` | POST | Déclenche un export manuel |

## API Kizeo Forms v3

Base URL: `https://www.kizeoforms.com/rest/v3`

| Endpoint | Description |
|----------|-------------|
| `GET /forms` | Liste des formulaires |
| `GET /forms/{id}/data/unread` | Entrées non lues |
| `GET /forms/{id}/data` | Toutes les entrées |
| `GET /forms/{id}/exports` | Templates d'export |
| `GET /forms/{id}/data/{data_id}/pdf` | Export PDF standard |
| `GET /forms/{id}/data/{data_id}/exports/{export_id}/pdf` | Export PDF custom |
| `POST /forms/{id}/markasreadbyaction` | Marquer comme lu |
| `GET /users` | Liste des utilisateurs |

Header requis: `Authorization: {KIZEO_TOKEN}`

## Configuration .env

```env
# Kizeo Forms API
KIZEO_API_URL=https://www.kizeoforms.com/rest/v3
KIZEO_TOKEN=xxx
KIZEO_FORM_IDS=["form_id_1","form_id_2"]

# Dropbox
DROPBOX_APP_KEY=xxx
DROPBOX_APP_SECRET=xxx
DROPBOX_ACCESS_TOKEN=xxx
DROPBOX_REFRESH_TOKEN=xxx
DROPBOX_UPLOAD_FOLDER=/Horodatage

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=console
```

## Pipeline d'export (main.py)

```
run(form_ids, only_unread=True)
│
├── Pour chaque formulaire:
│   ├── get_unread_data() ou get_recent_data()
│   │
│   └── Pour chaque entrée:
│       ├── get_exports() → sélectionne template Word
│       ├── export_pdf() → télécharge le PDF
│       ├── upload_file() → envoie vers Dropbox
│       └── mark_as_read() → marque comme traité
```

## Frontend React

- **Stack**: React 19 + Vite + Lucide icons
- **Port dev**: 5173 (npm run dev)
- **API**: Se connecte à `http://localhost:8000`

### Vues disponibles
- **Dashboard**: Stats et aperçu rapide
- **Formulaires**: Liste + recherche + export en masse
- **Données formulaire**: Table des saisies + export individuel
- **Utilisateurs**: Liste des users Kizeo
- **Paramètres**: Affichage config (lecture seule)

## Commandes

```bash
# Backend
cd /home/name/Musique/E-kizeo
source venv/bin/activate
python server.py              # Lance l'API sur port 8000
python main.py                # Exécute le pipeline une fois

# Frontend
cd frontend
npm install
npm run dev                   # Lance sur port 5173
```

## Dépendances principales

### Python (requirements.txt)
- `fastapi` + `uvicorn` : API web
- `httpx` : Client HTTP pour Kizeo API
- `dropbox` : SDK Dropbox
- `pydantic-settings` : Configuration typée
- `structlog` : Logging structuré
- `PyMuPDF` : Manipulation PDF
- `qrcode[pil]` : Génération QR codes

### Frontend (package.json)
- `react` : UI
- `vite` : Build tool
- `lucide-react` : Icônes

## Problèmes courants

### Export échoue
- Vérifier `KIZEO_TOKEN` valide
- Vérifier que le formulaire a des entrées non lues
- Vérifier les logs structlog pour l'erreur exacte

### Upload Dropbox échoue
- Vérifier tokens Dropbox (access + refresh)
- Vérifier que le dossier `DROPBOX_UPLOAD_FOLDER` existe
- Les tokens expirent, utiliser refresh_token

### Frontend ne se connecte pas
- Vérifier que le backend tourne sur port 8000
- CORS est configuré pour accepter toutes les origines
- Vérifier la console navigateur pour les erreurs

## Webhook Kizeo

Pour recevoir les notifications automatiques:
1. Configurer le webhook dans Kizeo Forms
2. URL: `http://votre-serveur:8000/webhook`
3. Payload attendu: `{"form_id": "xxx", "data_id": "xxx"}`

Le webhook déclenche `process_single_entry()` en tâche de fond.

## Structure des données Kizeo

Entrée de formulaire:
```json
{
  "_id": "123456",
  "_user_name": "Jean Dupont",
  "_create_time": "2024-01-15T10:30:00",
  "_read_status": "unread",
  "field_1": "valeur",
  ...
}
```

Export template:
```json
{
  "id": "export_123",
  "name": "Rapport Word",
  "type": "word"
}
```
