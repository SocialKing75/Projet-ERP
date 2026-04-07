# Export Monday -> Kizeo Mobile

## Structure du projet

```
.
├── .env               # Variables d'environnement
├── README.md          # Documentation
├── requirements.txt   # Dépendances
├── V2 mobile/
│   ├── webhook_server.py  # Serveur principal
│   ├── push_to_mobile.py  # Push API Kizeo
│   ├── export_excel.py    # Export Excel/Dropbox
│   ├── setup_webhook.py   # Config webhooks
│   └── agent.py           # Agent polling (alternative)
└── venv/              # Environnement Python
```

## Flux

```
Monday (FINIR) → webhook_server.py → export_excel.py → push_to_mobile.py → Kizeo Mobile
```

## Installation

```bash
source venv/bin/activate
pip install requests python-dotenv openpyxl dropbox
```

## Lancement

```bash
# Terminal 1: ngrok
ngrok http 8082

# Terminal 2: serveur
source venv/bin/activate
python "V2 mobile/webhook_server.py"

# Config webhook (une fois)
python "V2 mobile/setup_webhook.py" create https://URL-NGROK/webhook/monday
```

## Variables .env

| Variable | Description |
|----------|-------------|
| `MONDAY_API_TOKEN` | Token API Monday |
| `MONDAY_BOARD_ID` | ID du board (5092264068) |
| `MONDAY_STATUS_COLUMN_ID` | ID colonne statut |
| `MONDAY_TRIGGER_STATUS` | Statut declencheur (FINIR) |
| `WEBHOOK_PORT` | Port serveur (8082) |
| `KIZEO_TOKEN` | Token API Kizeo |
| `KIZEO_FORM_ID` | ID formulaire Kizeo |
| `KIZEO_RECIPIENT_USER_ID` | ID utilisateur destinataire |
| `DROPBOX_REFRESH_TOKEN` | Token Dropbox (optionnel) |

## Listes Kizeo utilisées

- **Villes** (298720): zone climatique
- **Base clients** (300528): donneurs d'ordres, entreprises, bureaux
