# B-Monday - Documentation Projet

## Objectif
Dashboard temps réel pour Monday.com. Affiche les données d'un board et reçoit les mises à jour en direct via webhooks et Socket.io.

## Architecture

```
/
├── backend/
│   ├── index.js           # Serveur Express + Socket.io (port 3001)
│   ├── package.json
│   └── .env               # MONDAY_API_TOKEN
├── frontend/
│   ├── src/
│   │   ├── App.jsx        # Application React
│   │   └── main.jsx       # Point d'entrée
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## Flux de données

```
Monday.com Board
      │
      ├── API GraphQL ──────► Backend ──────► Frontend (fetch initial)
      │                         │
      └── Webhook ─────────────►├── Socket.io ──► Frontend (temps réel)
                                │
                        POST /webhook
```

1. **Frontend** charge la liste des boards via `/api/boards`
2. **Utilisateur** sélectionne un board
3. **Frontend** récupère les données via `/api/board/:id`
4. **Monday.com** envoie des webhooks sur `/webhook` quand un item change
5. **Backend** émet l'événement via Socket.io
6. **Frontend** affiche les mises à jour en temps réel

## Routes API (Backend Express)

| Route | Méthode | Description |
|-------|---------|-------------|
| `/` | GET | Health check |
| `/api/boards` | GET | Liste tous les boards (id, name, workspace) |
| `/api/board/:boardId` | GET | Données d'un board (colonnes + items) |
| `/webhook` | POST | Réception webhooks Monday |

## API Monday.com GraphQL

Base URL: `https://api.monday.com/v2`

### Query: Liste des boards
```graphql
query {
  boards (limit: 100) {
    id
    name
    workspace { name }
  }
}
```

### Query: Données d'un board
```graphql
query {
  boards (ids: [BOARD_ID]) {
    name
    columns { id, title, type }
    items_page (limit: 50) {
      items {
        id
        name
        column_values { id, text, value }
      }
    }
  }
}
```

Header requis: `Authorization: {MONDAY_API_TOKEN}`

## Configuration .env (backend)

```env
MONDAY_API_TOKEN=eyJ...
PORT=3001
```

## Socket.io Events

| Event | Direction | Description |
|-------|-----------|-------------|
| `connect` | Server → Client | Connexion établie |
| `disconnect` | Server → Client | Déconnexion |
| `monday_event` | Server → Client | Mise à jour Monday reçue |

### Structure d'un monday_event
```json
{
  "type": "update_column_value",
  "pulseId": "123456",
  "pulseName": "Nom de l'item",
  "boardId": "789",
  "columnId": "status",
  "columnTitle": "Statut",
  "value": { "label": "Done" }
}
```

## Frontend React

- **Stack**: React 19 + Vite + Socket.io-client
- **Port dev**: 5173
- **Backend**: Se connecte à `http://localhost:3001`

### Fonctionnalités
- Liste déroulante des boards disponibles
- Tableau des items avec colonnes dynamiques
- Indicateur de connexion LIVE/OFFLINE
- Feed temps réel des événements webhook

## Commandes

```bash
# Backend
cd /home/name/Musique/B-Monday/backend
npm install
node index.js              # ou nodemon index.js

# Frontend
cd /home/name/Musique/B-Monday/frontend
npm install
npm run dev                # Lance sur port 5173
```

## Dépendances

### Backend (package.json)
- `express` : Serveur HTTP
- `socket.io` : WebSocket temps réel
- `axios` : Client HTTP pour API Monday
- `cors` : Cross-origin
- `dotenv` : Variables d'environnement
- `nodemon` : Hot reload dev

### Frontend (package.json)
- `react` : UI
- `socket.io-client` : Client WebSocket
- `vite` : Build tool

## Webhook Monday.com

Pour recevoir les mises à jour en temps réel :
1. Dans Monday.com → Automatisations
2. Créer : "Quand une colonne change → Envoyer webhook"
3. URL: `http://votre-serveur:3001/webhook`

Le webhook Monday envoie un challenge initial que le backend renvoie automatiquement.

## Problèmes courants

### Board ne charge pas
- Vérifier `MONDAY_API_TOKEN` dans `.env`
- Vérifier que le token a accès au board
- Regarder les logs backend pour erreurs GraphQL

### Pas de mises à jour temps réel
- Vérifier connexion Socket.io (indicateur LIVE)
- Vérifier que le webhook Monday est configuré
- L'URL webhook doit être accessible publiquement (ngrok si local)

### CORS errors
- Le backend accepte toutes les origines (`origin: "*"`)
- Vérifier que le frontend pointe vers le bon port

## Structure des données Monday

### Board
```json
{
  "name": "Mon Board",
  "columns": [
    { "id": "status", "title": "Statut", "type": "status" },
    { "id": "date", "title": "Date", "type": "date" }
  ],
  "items_page": {
    "items": [
      {
        "id": "123",
        "name": "Item 1",
        "column_values": [
          { "id": "status", "text": "En cours", "value": "{...}" }
        ]
      }
    ]
  }
}
```
