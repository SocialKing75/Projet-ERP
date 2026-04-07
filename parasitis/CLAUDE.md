# d'Orchestre - Contexte Projet

> Ce fichier fournit le contexte complet du projet. Lis-le en priorite pour eviter de parser tous les fichiers source.

## Objectif

Orchestrateur Python automatisant la generation de documents PDF signes electroniquement pour des interventions terrain. Il coordonne 6 services externes dans un workflow sequentiel declenche par webhook.

## Architecture

```
0-GRANDCHEF/
├── server.py              # Serveur FastAPI - webhooks Monday/Kizeo
├── orchestrator.py        # Moteur workflow 8 etapes (2 phases)
├── config.py              # Configuration Pydantic (lit .env)
├── state.py               # Persistance JSON par item
├── notifier.py            # Envoi emails SMTP
├── pdf_utils.py           # Insertion QR codes dans PDF
├── requirements.txt       # Dependances Python
├── .env                   # Variables d'environnement (secrets)
├── workflow_state/        # Fichiers JSON d'etat par workflow
├── static/                # Dashboard HTML
└── clients/
    ├── monday_client.py   # API GraphQL Monday.com
    ├── kizeo_client.py    # API REST Kizeo Forms
    ├── qrcode_client.py   # Service QR dynamiques (Vercel)
    ├── Certignaaa_client.py  # APICertignan (cachet electronique)
    ├── fidealis_client.py # Scraping Fidealis (legacy)
    ├── fidealis_local_client.py  # API locale Node.js Fidealis
    └── dropbox_client.py  # SDK Dropbox
```

## Workflow (2 phases, 8 etapes)

### Phase A (synchrone, declenche par webhook Monday)
```
1. fetch_monday_item   → Recupere les donnees de l'item Monday (nom, adresse, etc.)
2. open_kizeo          → Ouvre le formulaire Kizeo dans le navigateur
   → PAUSE (attend webhook Kizeo)
```

### Phase B (async, declenche par webhook Kizeo)
```
   GARDE-FOU              → Verifie le champ VRAI/FAUX dans Kizeo
                            Si FAUX → workflow annule (status=cancelled)
                            Si VRAI → continue normalement
3. export_kizeo_pdf      → Exporte le PDF depuis les donnees Kizeo
4. generate_qrcodes      → Cree 2 QR codes dynamiques + les insere dans le PDF
4b.insert_fidealis_url   → Recupere URL Fidealis + insere lien hypertexte dans PDF
5. Certigna_seal          → Appose un cachet electronique Certigna (polling async)
6. upload_signed_pdf     → Upload sur Dropbox + Monday
7. update_qrcodes        → Met a jour les QR codes avec URLs finales
8. notify                → Email de confirmation a l'equipe
```

### Gestion des erreurs
- Etapes 1-7 : **bloquantes** (echec = arret + email d'alerte)
- Etape 8 (notify) : non-bloquante (warning si echec)
- Certigna : polling avec backoff exponentiel (5s → 60s, max 30 tentatives)

## Services externes integres

| Service | Usage | Client |
|---------|-------|--------|
| **Monday.com** | Source des items, stockage fichiers | GraphQL API |
| **Kizeo Forms** | Formulaires terrain, export PDF | REST API |
| **QR Code (Vercel)** | QR dynamiques modifiables | HTTP async |
| **Certigna** | Cachet electronique legale | REST API |
| **Fidealis** | Verification dossiers (via API locale Node.js) | HTTP local |
| **Dropbox** | Stockage PDF signes | SDK Python |

## Endpoints API

| Methode | URL | Description |
|---------|-----|-------------|
| `GET` | `/` | Dashboard HTML |
| `GET` | `/health` | Healthcheck |
| `POST` | `/webhook/monday` | Declenche Phase A |
| `GET/POST` | `/webhook/kizeo` | Declenche Phase B |
| `GET` | `/workflows` | Liste tous les workflows |
| `GET` | `/workflows/{item_id}` | Detail d'un workflow |

## Fichiers d'etat

Chaque workflow genere 2 fichiers JSON dans `workflow_state/` :
- `{item_id}.json` : etat complet (status, etapes, erreurs)
- `{item_id}.waiting.json` : donnees de handoff Phase A → B

## Configuration (.env)

Variables essentielles :
```
MONDAY_API_TOKEN, MONDAY_BOARD_ID
KIZEO_TOKEN, KIZEO_FORM_ID, KIZEO_EXPORT_NAME
KIZEO_GUARD_FIELD (defaut: "choix") → champ VRAI/FAUX garde-fou
QRCODE_BASE_URL, QRCODE_ADMIN_TOKEN
Certigna_API_KEY, Certigna_ENV (sandbox|production)
DROPBOX_APP_KEY, DROPBOX_APP_SECRET, DROPBOX_REFRESH_TOKEN
FIDEALIS_LOCAL_API_URL (default: http://localhost:3001)
SMTP_USER, SMTP_PASSWORD, NOTIFY_RECIPIENTS
```

## Conventions de code

- Python 3.12+, async/await pour I/O non-bloquant
- Logs en francais sans accents (`logger.info("Etape X terminee")`)
- Clients autonomes dans `clients/` avec leur propre gestion d'erreurs
- Etat persiste atomiquement (tempfile + os.replace)
- FastAPI BackgroundTasks pour execution non-bloquante des webhooks

## Commandes utiles

```bash
# Demarrer le serveur
source venv/bin/activate && python server.py

# Tuer le port si occupe
fuser -k 8080/tcp

# Voir les workflows
curl http://localhost:8080/workflows
```

## Dependances externes

L'API Fidealis locale (`C - API fidealis/server.js`) est demarree automatiquement par l'orchestrateur si necessaire. Elle tourne sur le port 3001.
