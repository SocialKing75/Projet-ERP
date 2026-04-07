# Monday Mail Automatique - Documentation Projet

## Objectif
Application Node.js qui envoie automatiquement des emails via SMTP IONOS lorsqu'un statut change dans Monday.com. Utilisée par PARASITIS (bureau de contrôle COFRAC) pour notifier les clients lors de la planification d'inspections.

## Architecture

```
/
├── src/
│   ├── server.js              # Point d'entrée Express (port 3001)
│   ├── services/
│   │   ├── emailService.js    # Envoi emails via nodemailer
│   │   ├── mondayService.js   # API Monday.com (GraphQL)
│   │   └── logger.js          # Logs fichier + console
│   ├── middleware/
│   │   └── mondayValidator.js # Validation webhooks Monday
│   ├── templates/
│   │   └── emailTemplate.js   # Templates HTML emails
│   └── public/
│       └── dashboard.html     # Interface web de suivi
├── logs/
│   └── emails.log             # Historique des envois
├── .env                       # Configuration (secrets)
├── PARASITISLOGO.png          # Logo embarqué dans les emails
└── ngrok.exe                  # Tunnel pour accès externe (Windows)
```

## Flux de données

1. **Monday.com** change un statut sur un item
2. **Webhook** envoyé vers `https://[ngrok-domain]/webhook`
3. **mondayValidator.js** extrait les données (email, statut, etc.)
4. **mondayService.js** récupère les données complètes via API Monday
5. **emailService.js** envoie l'email selon le template approprié
6. **logger.js** enregistre le résultat dans `logs/emails.log`
7. **dashboard.html** affiche l'historique via `/api/email-logs`

## Statuts qui déclenchent un email

| Statut Monday | Template | Description |
|---------------|----------|-------------|
| `NRP` | `nrp` | Ne Répond Pas - tentative de contact |
| `PLANIFIE` / `PLANIFIÉ` / `RDV` | `rdv` | Confirmation de rendez-vous |
| Autres | - | Ignorés (pas d'email) |

## Colonnes Monday requises

Pour que l'email soit envoyé, l'item doit avoir ces colonnes remplies :
- **E-mail** : adresse du destinataire
- **Date** : date d'inspection
- **Adresse** : lieu du RDV
- **Type de Contrôle** : nature des travaux
- **Heure** : heure du RDV
- **Inspecteur** : nom du contrôleur

Si un champ manque, l'envoi est bloqué (garde-fou) et loggé comme erreur.

## Routes API

| Route | Méthode | Description |
|-------|---------|-------------|
| `/webhook` | POST | Réception webhooks Monday |
| `/health` | GET | Vérification serveur actif |
| `/test-smtp` | GET | Test connexion SMTP |
| `/test-email` | POST | Envoi email de test `{to: "email"}` |
| `/send-email` | POST | Envoi manuel `{to, subject, ...}` |
| `/dashboard` | GET | Interface web historique |
| `/api/email-logs` | GET | JSON historique emails |
| `/api/config` | GET | URL publique ngrok |
| `/api/shutdown` | POST | Arrêt propre du serveur |
| `/logs` | GET | 50 dernières lignes de log |

## Configuration .env

```env
PORT=3001
SMTP_HOST=smtp.ionos.fr
SMTP_PORT=587
SMTP_USER=xxx@parasitis.com
SMTP_PASS=***
EMAIL_FROM_NAME=Parasitis
EMAIL_FROM_ADDRESS=xxx@parasitis.com
MONDAY_API_TOKEN=***
NGROK_domaine=xxx.ngrok-free.dev
LOG_FILE=logs/emails.log
```

## Templates email

- **default** : message générique
- **nrp** : "Nous avons tenté de vous joindre..."
- **rdv** : confirmation avec date/heure/lieu/inspecteur
- **confirmation** : confirmation générique
- **notification** : notification avec bouton action
- **reminder** : rappel avec date limite

## Déploiement Windows

1. Placer `.env`, `ngrok.exe`, `PARASITISLOGO.png` à côté de l'exécutable
2. Créer le dossier `logs/` manuellement si nécessaire
3. Double-cliquer sur l'exe -> dashboard s'ouvre automatiquement
4. Ngrok démarre auto si `NGROK_domaine` est configuré

## Problèmes courants

### Historique vide dans le dashboard
- Aucun email n'a été envoyé
- Le dossier `logs/` n'existe pas
- Vérifier `logs/emails.log` existe

### Webhook Monday ne fonctionne pas
- Vérifier l'URL ngrok dans Monday : `https://[domain]/webhook`
- Vérifier que ngrok est lancé (pas d'erreur ERR_NGROK_8012)
- Vérifier que le serveur tourne (port 3001)

### Email non envoyé malgré webhook reçu
- Statut non géré (doit être NRP ou PLANIFIE)
- Champs obligatoires manquants (voir logs)
- Email client invalide ou manquant

## Commandes de test

```powershell
# Test connexion SMTP
Invoke-WebRequest -Uri "http://localhost:3001/test-smtp"

# Envoi email test
Invoke-WebRequest -Uri "http://localhost:3001/test-email" -Method POST -ContentType "application/json" -Body '{"to": "email@example.com"}'

# Test webhook manuellement
Invoke-WebRequest -Uri "http://localhost:3001/webhook" -Method POST -ContentType "application/json" -Body '{"challenge": "test"}'
```

## Dépendances principales

- `express` : serveur HTTP
- `nodemailer` : envoi emails SMTP
- `dotenv` : variables d'environnement
- API Monday.com GraphQL (fetch natif)
