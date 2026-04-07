#!/usr/bin/env python3
"""
Agent Monday -> Kizeo Mobile

Surveille Monday pour les changements de statut et pousse vers Kizeo Mobile.
"""

import os
import sys
import time
import requests
from datetime import datetime
from dotenv import load_dotenv

# Charger le .env du parent
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from push_to_mobile import push_to_mobile

# Configuration Monday
MONDAY_API_URL = 'https://api.monday.com/v2'
MONDAY_API_TOKEN = os.getenv('MONDAY_API_TOKEN')
MONDAY_BOARD_ID = os.getenv('MONDAY_BOARD_ID')
MONDAY_STATUS_COLUMN_ID = os.getenv('MONDAY_STATUS_COLUMN_ID', 'color_mm0ww6sp')
MONDAY_TRIGGER_STATUS = os.getenv('MONDAY_TRIGGER_STATUS', 'FINIR')

# Configuration Agent
POLL_INTERVAL = int(os.getenv('POLL_INTERVAL_MS', 30000)) // 1000  # en secondes

# Items déjà traités
processed_items = set()


def monday_query(query: str, variables: dict | None = None):
    """Exécute une requête GraphQL Monday"""
    headers = {
        'Authorization': MONDAY_API_TOKEN,
        'Content-Type': 'application/json',
        'API-Version': '2024-01'
    }

    response = requests.post(
        MONDAY_API_URL,
        json={'query': query, 'variables': variables or {}},
        headers=headers
    )
    response.raise_for_status()

    data = response.json()
    if data.get('errors'):
        raise RuntimeError(f"Monday API Error: {data['errors']}")

    return data.get('data', {})


def get_items_with_status(status: str):
    """Récupère les items avec un statut spécifique"""
    query = """
    query ($boardId: [ID!]!) {
        boards(ids: $boardId) {
            columns {
                id
                title
            }
            items_page(limit: 100) {
                items {
                    id
                    name
                    column_values {
                        id
                        type
                        text
                        value
                    }
                }
            }
        }
    }
    """

    data = monday_query(query, {'boardId': [MONDAY_BOARD_ID]})
    board = data.get('boards', [{}])[0]
    items = board.get('items_page', {}).get('items', [])
    columns = board.get('columns', [])

    # Map des colonnes
    column_map = {col['id']: col['title'] for col in columns}

    # Filtrer par statut
    matching_items = []
    for item in items:
        for cv in item.get('column_values', []):
            cv['title'] = column_map.get(cv['id'], cv['id'])

        # Trouver la colonne de statut
        status_col = next(
            (cv for cv in item['column_values'] if cv['id'] == MONDAY_STATUS_COLUMN_ID),
            None
        )

        status_text = status_col.get('text') if status_col else None
        if status_text and status_text.upper() == status.upper():
            matching_items.append(item)

    return matching_items


def extract_monday_data(item: dict) -> dict:
    """Extrait les données d'un item Monday"""
    data = {
        'id': item['id'],
        'name': item['name'],
    }

    for cv in item.get('column_values', []):
        # Normaliser le nom de la colonne
        title = cv.get('title', cv['id'])
        key = title.lower().replace(' ', '_').replace("'", '_')

        # Enlever les accents
        import unicodedata
        key = unicodedata.normalize('NFD', key)
        key = ''.join(c for c in key if unicodedata.category(c) != 'Mn')

        if cv.get('text'):
            data[key] = cv['text']

    return data


def process_item(item: dict):
    """Traite un item Monday"""
    item_id = item['id']

    if item_id in processed_items:
        return False

    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Traitement: {item['name']} (ID: {item_id})")

    try:
        # Extraire les données
        monday_data = extract_monday_data(item)
        print(f"  Données extraites: {list(monday_data.keys())}")

        # Pousser vers Kizeo Mobile
        result = push_to_mobile(monday_data)

        if result:
            processed_items.add(item_id)
            print("  ✓ Envoyé vers Kizeo Mobile")
            return True

    except Exception as e:
        print(f"  ✗ Erreur: {e}")

    return False


def poll_cycle():
    """Un cycle de polling"""
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Polling Monday (statut: {MONDAY_TRIGGER_STATUS})...")

    try:
        items = get_items_with_status(MONDAY_TRIGGER_STATUS)
        print(f"  {len(items)} item(s) trouvé(s)")

        for item in items:
            process_item(item)

    except Exception as e:
        print(f"  Erreur polling: {e}")


def main():
    """Point d'entrée principal"""
    print("=" * 50)
    print("Agent Monday -> Kizeo Mobile")
    print("=" * 50)
    print(f"Board ID: {MONDAY_BOARD_ID}")
    print(f"Statut cible: {MONDAY_TRIGGER_STATUS}")
    print(f"Intervalle: {POLL_INTERVAL}s")
    print("=" * 50)

    if not MONDAY_API_TOKEN:
        print("ERREUR: MONDAY_API_TOKEN manquant!")
        sys.exit(1)

    # Premier cycle immédiat
    poll_cycle()

    # Boucle de polling
    print("\nAgent démarré. Ctrl+C pour arrêter.")
    try:
        while True:
            time.sleep(POLL_INTERVAL)
            poll_cycle()
    except KeyboardInterrupt:
        print("\nArrêt de l'agent.")


if __name__ == '__main__':
    main()
