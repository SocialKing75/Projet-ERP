# Guide de Configuration Monday.com

Ce guide explique comment configurer les webhooks Monday.com pour déclencher automatiquement l'envoi d'emails.

## Prérequis

1. Un compte Monday.com avec accès administrateur au tableau
2. Votre serveur d'automatisation déployé et accessible publiquement
3. L'URL de votre webhook (ex: `https://votre-serveur.com/webhook`)

## Étape 1 : Préparer votre tableau Monday

### Colonnes recommandées

Pour que l'automatisation fonctionne correctement, votre tableau devrait contenir ces colonnes :

| Nom de colonne | Type Monday | ID suggéré | Description |
|----------------|-------------|------------|-------------|
| Email Client | Email | `email_client` | Adresse email du destinataire |
| Nom Client | Texte | `nom_client` | Nom du client pour personnalisation |
| Statut | Statut | `status` | Déclenche l'envoi selon la valeur |
| Message | Texte long | `message` | Message personnalisé (optionnel) |

### Exemple de structure de tableau

```
┌────────────────┬─────────────────────────┬──────────────┬─────────────────┐
│ Nom du projet  │ Email Client            │ Nom Client   │ Statut          │
├────────────────┼─────────────────────────┼──────────────┼─────────────────┤
│ Projet Alpha   │ client@exemple.fr       │ Jean Dupont  │ En attente      │
│ Projet Beta    │ contact@societe.com     │ Marie Martin │ Confirmé        │
└────────────────┴─────────────────────────┴──────────────┴─────────────────┘
```

## Étape 2 : Créer l'intégration webhook

### Méthode 1 : Via les Automations Monday

1. Ouvrez votre tableau Monday
2. Cliquez sur **"Intégrations"** (icône puzzle) en haut à droite
3. Recherchez **"Webhooks"**
4. Choisissez **"Webhooks by monday.com"**
5. Sélectionnez le déclencheur souhaité :
   - "When status changes to something" (quand le statut change)
   - "When item is created" (quand un élément est créé)
   - "When column changes" (quand une colonne change)

6. Configurez le webhook :
   - **URL** : `https://votre-serveur.com/webhook`
   - **Méthode** : POST
   - **Headers** (optionnel) : Ajoutez votre secret pour la validation

### Méthode 2 : Via l'API Monday (Avancé)

Utilisez l'API GraphQL de Monday pour créer un webhook :

```graphql
mutation {
  create_webhook (
    board_id: VOTRE_BOARD_ID,
    url: "https://votre-serveur.com/webhook",
    event: change_column_value
  ) {
    id
    board_id
  }
}
```

### Types d'événements disponibles

| Événement | Description | Déclencheur |
|-----------|-------------|-------------|
| `change_status_column_value` | Changement de statut | Quand le statut d'un item change |
| `change_column_value` | Changement de colonne | Quand une colonne est modifiée |
| `create_item` | Création d'item | Quand un nouvel item est créé |
| `change_specific_column_value` | Colonne spécifique | Quand une colonne précise change |

## Étape 3 : Configuration des déclencheurs

### Exemple 1 : Email quand le statut passe à "Confirmé"

1. Créez une automation :
   ```
   QUAND le statut change en "Confirmé"
   ALORS envoyer webhook vers https://votre-serveur.com/webhook
   ```

2. Le payload envoyé ressemblera à :
   ```json
   {
     "event": {
       "type": "change_status_column_value",
       "boardId": 123456789,
       "pulseId": 987654321,
       "pulseName": "Projet Alpha",
       "columnId": "status",
       "columnTitle": "Statut",
       "columnType": "color",
       "value": {
         "label": {
           "index": 1,
           "text": "Confirmé",
           "style": { "color": "#00c875" }
         }
       },
       "previousValue": {
         "label": {
           "index": 0,
           "text": "En attente"
         }
       },
       "userId": 12345678
     }
   }
   ```

### Exemple 2 : Email à la création d'un item

1. Créez une automation :
   ```
   QUAND un item est créé
   ALORS envoyer webhook vers https://votre-serveur.com/webhook
   ```

## Étape 4 : Payload webhook détaillé

### Structure complète du payload

```json
{
  "event": {
    "type": "change_column_value",
    "boardId": 123456789,
    "groupId": "nouveau_groupe",
    "pulseId": 987654321,
    "pulseName": "Nom de l'item",
    "userId": 12345678,
    "triggerTime": "2024-01-15T10:30:00.000Z",
    "subscriptionId": 11111111,
    "columnId": "status",
    "columnTitle": "Statut",
    "columnType": "color",
    "value": {
      "label": {
        "index": 1,
        "text": "Confirmé",
        "style": {
          "color": "#00c875",
          "border": "#00c875",
          "var_name": "green-shadow"
        }
      }
    },
    "previousValue": {
      "label": {
        "index": 0,
        "text": "En attente",
        "style": {
          "color": "#fdab3d",
          "border": "#fdab3d",
          "var_name": "orange-shadow"
        }
      }
    },
    "columnValues": {
      "email_client": {
        "email": "client@exemple.fr",
        "text": "client@exemple.fr"
      },
      "nom_client": {
        "text": "Jean Dupont"
      },
      "message": {
        "text": "Message personnalisé optionnel"
      },
      "status": {
        "label": "Confirmé"
      }
    }
  }
}
```

## Étape 5 : Mapping des colonnes

### Colonnes automatiquement détectées

Le serveur détecte automatiquement ces colonnes :

| Type de données | IDs recherchés |
|-----------------|----------------|
| Email | `email`, `e-mail`, `mail`, `client_email`, `email_client` |
| Nom | `name`, `nom`, `client`, `client_name`, `nom_client`, `contact` |

### Colonnes personnalisées

Toutes les autres colonnes sont disponibles via `{{nom_colonne}}` dans les templates.

## Étape 6 : Tester la configuration

### Test du challenge Monday

Lors de la création du webhook, Monday envoie un challenge :

```json
{
  "challenge": "abc123xyz"
}
```

Votre serveur doit répondre :

```json
{
  "challenge": "abc123xyz"
}
```

### Test manuel avec cURL

```bash
# Tester le endpoint webhook
curl -X POST https://votre-serveur.com/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "event": {
      "type": "change_status_column_value",
      "boardId": 123456,
      "pulseId": 789012,
      "pulseName": "Test Item",
      "columnValues": {
        "email_client": {
          "email": "test@example.com",
          "text": "test@example.com"
        },
        "nom_client": {
          "text": "Test User"
        },
        "status": {
          "label": "Confirmé"
        }
      }
    }
  }'
```

## Bonnes pratiques

### Sécurité

1. **Utilisez HTTPS** pour votre endpoint webhook
2. **Validez les signatures** Monday avec `MONDAY_WEBHOOK_SECRET`
3. **Limitez les IP** si possible aux serveurs Monday

### Performance

1. **Répondez rapidement** (< 5 secondes) aux webhooks
2. **Traitez en async** les opérations longues
3. **Gérez les doublons** (Monday peut renvoyer le même webhook)

### Débogage

1. Vérifiez les logs : `GET /logs`
2. Testez la connexion SMTP : `GET /test-smtp`
3. Testez un email : `POST /test-email`

## Dépannage

### Le webhook ne se déclenche pas

- Vérifiez que l'URL est accessible publiquement
- Testez avec `curl` depuis un serveur externe
- Vérifiez les logs Monday dans les paramètres d'intégration

### L'email n'est pas envoyé

- Vérifiez la colonne email dans Monday
- Consultez les logs : `GET /logs`
- Testez la connexion SMTP : `GET /test-smtp`

### Erreur de validation

- Vérifiez que `MONDAY_WEBHOOK_SECRET` correspond
- Testez sans validation en commentant le secret

## Support

Pour plus d'informations sur les webhooks Monday :
- [Documentation officielle Monday API](https://developer.monday.com/api-reference/docs/webhooks)
- [Guide des intégrations](https://support.monday.com/hc/en-us/articles/360003530679)
