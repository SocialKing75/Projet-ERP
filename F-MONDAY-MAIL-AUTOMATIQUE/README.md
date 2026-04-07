# Monday Email Automation

Serveur Node.js d'automatisation d'emails déclenché par les webhooks Monday.com, avec envoi via SMTP IONOS.

## Fonctionnalités

- Réception et validation des webhooks Monday.com
- Envoi d'emails automatiques via SMTP IONOS (STARTTLS)
- Templates HTML responsives personnalisables
- Variables dynamiques depuis Monday (nom client, statut, etc.)
- Support des pièces jointes
- Logging complet dans fichier et console
- API REST pour envoi manuel et monitoring

## Architecture

```
monday-email-automation/
├── src/
│   ├── server.js                 # Serveur Express principal
│   ├── services/
│   │   ├── emailService.js       # Service d'envoi d'emails
│   │   └── logger.js             # Service de logging
│   ├── middleware/
│   │   └── mondayValidator.js    # Validation webhooks Monday
│   └── templates/
│       └── emailTemplate.js      # Templates HTML
├── docs/
│   └── MONDAY_SETUP.md           # Guide configuration Monday
├── logs/                         # Fichiers de logs
├── .env.example                  # Exemple de configuration
├── package.json
└── README.md
```

## Installation

### 1. Cloner et installer les dépendances

```bash
cd "F-MONDAY MAIL AUTOMATIQUE"
npm install
```

### 2. Configurer les variables d'environnement

```bash
# Copier le fichier exemple
cp .env.example .env

# Éditer avec vos informations
nano .env
```

### 3. Configuration SMTP IONOS

Dans le fichier `.env`, configurez :

```env
# SMTP IONOS
SMTP_HOST=smtp.ionos.fr
SMTP_PORT=587
SMTP_SECURE=false
SMTP_USER=votre-email@votre-domaine.fr
SMTP_PASS=votre-mot-de-passe

# Expéditeur
EMAIL_FROM_NAME=Mon Entreprise
EMAIL_FROM_ADDRESS=contact@votre-domaine.fr
```

### 4. Démarrer le serveur

```bash
# Mode production
npm start

# Mode développement (auto-reload)
npm run dev
```

## Endpoints API

| Méthode | Route | Description |
|---------|-------|-------------|
| GET | `/health` | Vérification du serveur |
| GET | `/test-smtp` | Test connexion SMTP |
| POST | `/test-email` | Envoi email de test |
| POST | `/webhook` | Réception webhooks Monday |
| POST | `/send-email` | Envoi email manuel |
| GET | `/logs` | Voir les logs récents |

### Exemples d'utilisation

#### Tester la connexion SMTP

```bash
curl http://localhost:3000/test-smtp
```

#### Envoyer un email de test

```bash
curl -X POST http://localhost:3000/test-email \
  -H "Content-Type: application/json" \
  -d '{"to": "destinataire@example.com"}'
```

#### Envoyer un email manuellement

```bash
curl -X POST http://localhost:3000/send-email \
  -H "Content-Type: application/json" \
  -d '{
    "to": "client@example.com",
    "subject": "Confirmation de commande",
    "clientName": "Jean Dupont",
    "message": "Votre commande a été confirmée.",
    "templateType": "confirmation"
  }'
```

## Configuration Monday.com

Voir le guide complet : [docs/MONDAY_SETUP.md](docs/MONDAY_SETUP.md)

### Résumé rapide

1. Créez les colonnes nécessaires dans votre tableau Monday :
   - `email_client` (type Email)
   - `nom_client` (type Texte)
   - `status` (type Statut)

2. Ajoutez une intégration webhook :
   - Allez dans Intégrations > Webhooks
   - URL : `https://votre-serveur.com/webhook`
   - Déclencheur : "Quand le statut change"

3. Testez avec un changement de statut

## Templates d'emails

4 templates disponibles :

| Template | Usage | Variables |
|----------|-------|-----------|
| `default` | Email générique | `clientName`, `message`, `itemName` |
| `confirmation` | Confirmations | `clientName`, `itemName`, `status`, `date` |
| `notification` | Notifications | `clientName`, `message`, `actionUrl` |
| `reminder` | Rappels | `clientName`, `itemName`, `dueDate` |

### Variables disponibles

Les variables sont remplacées automatiquement dans les templates :

- `{{clientName}}` - Nom du client
- `{{itemName}}` - Nom de l'item Monday
- `{{message}}` - Message personnalisé
- `{{status}}` - Statut actuel
- `{{companyName}}` - Nom de l'entreprise
- `{{date}}` - Date
- `{{reference}}` - Référence
- Toute colonne Monday : `{{nom_colonne}}`

## Déploiement

### Local (développement)

```bash
npm run dev
# Le serveur écoute sur http://localhost:3000
```

### Serveur (production)

#### Avec PM2

```bash
# Installer PM2
npm install -g pm2

# Démarrer l'application
pm2 start src/server.js --name monday-email

# Configurer le démarrage automatique
pm2 startup
pm2 save
```

#### Avec Docker

```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
EXPOSE 3000
CMD ["node", "src/server.js"]
```

```bash
docker build -t monday-email .
docker run -d -p 3000:3000 --env-file .env monday-email
```

#### Avec systemd

```ini
# /etc/systemd/system/monday-email.service
[Unit]
Description=Monday Email Automation
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/app
ExecStart=/usr/bin/node src/server.js
Restart=on-failure
EnvironmentFile=/path/to/app/.env

[Install]
WantedBy=multi-user.target
```

### Reverse Proxy (Nginx)

```nginx
server {
    listen 80;
    server_name votre-domaine.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_cache_bypass $http_upgrade;
    }
}
```

## Sécurité

### Validation des webhooks

Configurez `MONDAY_WEBHOOK_SECRET` pour valider l'authenticité des webhooks :

```env
MONDAY_WEBHOOK_SECRET=votre-secret-32-caracteres
```

### Bonnes pratiques

- Utilisez HTTPS en production
- Ne commitez jamais le fichier `.env`
- Limitez les IP autorisées si possible
- Gardez les dépendances à jour

## Logs

Les logs sont écrits dans :
- Console (colorés)
- Fichier `logs/emails.log`

### Format des logs

```
[2024-01-15T10:30:00.000Z] [INFO] Email envoyé avec succès à client@example.com | Data: {"recipient":"client@example.com","subject":"Confirmation","success":true}
```

### Visualiser les logs

```bash
# Via l'API
curl http://localhost:3000/logs

# Directement
tail -f logs/emails.log
```

## Dépannage

### L'email n'est pas envoyé

1. Vérifiez la connexion SMTP : `GET /test-smtp`
2. Vérifiez les credentials dans `.env`
3. Consultez les logs : `GET /logs`

### Le webhook ne fonctionne pas

1. Vérifiez que le serveur est accessible publiquement
2. Testez avec cURL depuis l'extérieur
3. Vérifiez les logs Monday dans les paramètres d'intégration

### Erreur de certificat SMTP

Si vous avez des erreurs de certificat, ajoutez dans `.env` :

```env
NODE_TLS_REJECT_UNAUTHORIZED=0
```

(Non recommandé en production)

## Support

- Logs du serveur : `GET /logs`
- Test SMTP : `GET /test-smtp`
- Documentation Monday : [developer.monday.com](https://developer.monday.com)

## Licence

MIT
