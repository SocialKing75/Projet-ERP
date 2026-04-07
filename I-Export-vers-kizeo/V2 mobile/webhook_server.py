#!/usr/bin/env python3
"""
Serveur Webhook Monday -> Kizeo Mobile

Reçoit les webhooks Monday et pousse vers Kizeo Mobile instantanément.
Utiliser avec ngrok pour exposer le serveur local.
"""

import os
import json
import hashlib
import hmac
import requests
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from dotenv import load_dotenv

# Charger le .env du parent
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from push_to_mobile import push_to_mobile
from export_excel import export_to_excel_dropbox

# Configuration
PORT = int(os.getenv('WEBHOOK_PORT', 8082))
MONDAY_API_TOKEN = os.getenv('MONDAY_API_TOKEN')
MONDAY_SIGNING_SECRET = os.getenv('MONDAY_SIGNING_SECRET', '')
MONDAY_TRIGGER_STATUS = os.getenv('MONDAY_TRIGGER_STATUS', 'FINIR')
MONDAY_STATUS_COLUMN_ID = os.getenv('MONDAY_STATUS_COLUMN_ID', 'color_mm0ww6sp')

# Items déjà traités (évite les doublons dans la même session)
processed_items = set()


def log(msg):
    """Log avec timestamp"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    """Vérifie la signature du webhook Monday"""
    if not MONDAY_SIGNING_SECRET:
        return True  # Pas de vérification si pas de secret configuré

    expected = hmac.new(
        MONDAY_SIGNING_SECRET.encode(),
        body,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected, signature)


def fetch_monday_item(item_id: str) -> dict:
    """Récupère un item complet depuis l'API Monday"""
    url = "https://api.monday.com/v2"
    headers = {
        "Authorization": MONDAY_API_TOKEN,
        "Content-Type": "application/json",
        "API-Version": "2024-01"
    }

    # Query pour récupérer l'item avec toutes ses colonnes
    query = """
    query ($itemId: [ID!]) {
        items(ids: $itemId) {
            id
            name
            column_values {
                id
                text
                value
            }
        }
    }
    """

    response = requests.post(
        url,
        json={"query": query, "variables": {"itemId": [item_id]}},
        headers=headers
    )

    data = response.json()
    items = data.get('data', {}).get('items', [])

    if items:
        return items[0]
    return None


def extract_monday_data(item_id: str) -> dict:
    """Récupère et extrait les données d'un item Monday"""
    data = {}

    # Récupérer l'item complet depuis l'API Monday
    item = fetch_monday_item(item_id)
    if not item:
        log(f"  ⚠ Item {item_id} non trouvé")
        return data

    data['id'] = item.get('id')
    data['name'] = item.get('name', '')

    # Mapping des IDs de colonnes Monday vers nos clés
    COLUMN_MAPPING = {
        'text_mm0wtbyb': 'adresse_site',           # Adresse site
        'text_mm0xv2aa': 'cp_site',                # CP site
        'text_mm0xbahm': 'ville_site',             # Ville site
        'text_mm0wya06': 'nom_du_site',            # Nom du site
        'text_mm0weqmz': 'raison_social_beneficiaire',  # Raison social bénéficiaire
        'text_mm0w247c': 'adresse_beneficiaire',   # Adresse bénéficiaire
        'text_mm0wb2ks': 'cp_beneficiaire',        # CP bénéficiaire
        'text_mm0ww4am': 'ville_beneficiaire',     # Ville bénéficiaire
        'text_mm0w8rwh': 'siren_beneficiaire',     # SIREN bénéficiaire
        'text_mm0w8sfa': 'reference_interne',      # Référence interne
        'text_mm0w4z4m': 'numero_de_facture',      # Numéro de facture
        'text_mm0wce8r': 'reference_facture',      # Référence facture
        'text_mm0xhpc7': 'donneur_d_ordre',        # Donneur d'ordre (Bloc A15)
        'color_mm0waxph': 'fos',                   # FOS
        'text_mm0wpv6x': 'entreprise_travaux',     # Entreprise travaux (Bloc A16)
        'text_mm0w3sk8': 'bureau_etudes',          # Bureau d'études (Bloc A17)
    }

    # Extraire les valeurs des colonnes
    for col in item.get('column_values', []):
        col_id = col.get('id', '')
        text = col.get('text', '')

        if col_id in COLUMN_MAPPING and text:
            key = COLUMN_MAPPING[col_id]
            data[key] = text
            log(f"    {key}: {text[:50]}...")

    return data


class WebhookHandler(BaseHTTPRequestHandler):
    """Gestionnaire des requêtes webhook"""

    def do_POST(self):
        """Traite les webhooks POST"""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)

        # Vérifier la signature
        signature = self.headers.get('X-Monday-Signature', '')
        if not verify_webhook_signature(body, signature):
            log("⚠ Signature invalide")
            self.send_response(401)
            self.end_headers()
            return

        try:
            payload = json.loads(body.decode('utf-8'))
        except json.JSONDecodeError:
            log("⚠ JSON invalide")
            self.send_response(400)
            self.end_headers()
            return

        # Challenge Monday (vérification initiale)
        if 'challenge' in payload:
            log("✓ Challenge Monday reçu")
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'challenge': payload['challenge']}).encode())
            return

        # Traiter l'événement
        event = payload.get('event', {})
        event_type = event.get('type', '')

        log(f"Webhook reçu: {event_type}")

        # Vérifier si c'est un changement de statut
        if event_type == 'update_column_value':
            column_id = event.get('columnId', '')

            # Vérifier si c'est la colonne de statut
            if column_id == MONDAY_STATUS_COLUMN_ID:
                new_value = event.get('value', {})

                # Extraire le label du statut
                if isinstance(new_value, str):
                    try:
                        new_value = json.loads(new_value)
                    except json.JSONDecodeError:
                        pass

                status_label = ''
                if isinstance(new_value, dict):
                    status_label = new_value.get('label', {})
                    if isinstance(status_label, dict):
                        status_label = status_label.get('text', '')

                log(f"  Statut changé: {status_label}")

                # Vérifier si c'est le statut cible
                if status_label.upper() == MONDAY_TRIGGER_STATUS.upper():
                    item_id = str(event.get('pulseId', ''))

                    # Éviter les doublons
                    if item_id in processed_items:
                        log(f"  Item {item_id} déjà traité, ignoré")
                    else:
                        log(f"  → Déclenchement push pour item {item_id}")

                        # Récupérer les données complètes depuis l'API Monday
                        monday_data = extract_monday_data(item_id)

                        try:
                            # 1. Export vers Excel/Dropbox (ajoute zone climatique)
                            formatted_data = export_to_excel_dropbox(monday_data)

                            # 2. Pousser vers Kizeo Mobile avec données formatées
                            result = push_to_mobile(formatted_data)
                            if result:
                                processed_items.add(item_id)
                                log("  ✓ Export Excel + Push Kizeo réussi!")
                        except Exception as e:
                            log(f"  ✗ Erreur: {e}")

        # Répondre OK
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({'status': 'ok'}).encode())

    def do_GET(self):
        """Page de statut"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            'status': 'running',
            'trigger_status': MONDAY_TRIGGER_STATUS,
            'processed_count': len(processed_items)
        }).encode())

    def log_message(self, _format, *_args):
        """Désactive les logs HTTP par défaut"""
        pass


def main():
    """Point d'entrée principal"""
    print("=" * 50)
    print("Serveur Webhook Monday -> Kizeo Mobile")
    print("=" * 50)
    print(f"Port: {PORT}")
    print(f"Statut cible: {MONDAY_TRIGGER_STATUS}")
    print()
    print("Pour exposer via ngrok:")
    print(f"  ngrok http {PORT}")
    print()
    print("Puis configurer le webhook Monday avec l'URL ngrok")
    print("=" * 50)

    server = HTTPServer(('0.0.0.0', PORT), WebhookHandler)
    log(f"Serveur démarré sur http://localhost:{PORT}")
    log("En attente de webhooks... (Ctrl+C pour arrêter)")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("\nArrêt du serveur.")
        server.shutdown()


if __name__ == '__main__':
    main()
