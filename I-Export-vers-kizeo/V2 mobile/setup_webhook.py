#!/usr/bin/env python3
"""
Configure le webhook Monday pour les changements de statut
"""

import os
import sys
import requests
from dotenv import load_dotenv

# Charger le .env du parent
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

MONDAY_API_URL = 'https://api.monday.com/v2'
MONDAY_API_TOKEN = os.getenv('MONDAY_API_TOKEN')
MONDAY_BOARD_ID = os.getenv('MONDAY_BOARD_ID')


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


def list_webhooks():
    """Liste les webhooks existants"""
    query = """
    query ($boardId: ID!) {
        boards(ids: [$boardId]) {
            webhooks {
                id
                event
                board_id
                config
            }
        }
    }
    """

    data = monday_query(query, {'boardId': MONDAY_BOARD_ID})
    webhooks = data.get('boards', [{}])[0].get('webhooks', [])

    print(f"\nWebhooks existants pour le board {MONDAY_BOARD_ID}:")
    if not webhooks:
        print("  Aucun webhook configuré")
    else:
        for wh in webhooks:
            print(f"  - ID: {wh['id']}, Event: {wh['event']}")

    return webhooks


def create_webhook(url: str):
    """Crée un webhook pour les changements de colonnes"""
    query = """
    mutation ($boardId: ID!, $url: String!, $event: WebhookEventType!) {
        create_webhook(board_id: $boardId, url: $url, event: $event) {
            id
            board_id
        }
    }
    """

    # Événement: change_column_value (changement de valeur de colonne)
    data = monday_query(query, {
        'boardId': MONDAY_BOARD_ID,
        'url': url,
        'event': 'change_column_value'
    })

    webhook = data.get('create_webhook', {})
    print("\n✓ Webhook créé!")
    print(f"  ID: {webhook.get('id')}")
    print(f"  Board: {webhook.get('board_id')}")

    return webhook


def delete_webhook(webhook_id: str):
    """Supprime un webhook"""
    query = """
    mutation ($id: ID!) {
        delete_webhook(id: $id) {
            id
        }
    }
    """

    monday_query(query, {'id': webhook_id})
    print(f"✓ Webhook {webhook_id} supprimé")


def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python setup_webhook.py list              - Liste les webhooks")
        print("  python setup_webhook.py create <URL>      - Crée un webhook")
        print("  python setup_webhook.py delete <ID>       - Supprime un webhook")
        print()
        print("Exemple:")
        print("  python setup_webhook.py create https://abc123.ngrok.io/webhook")
        return

    action = sys.argv[1]

    if action == 'list':
        list_webhooks()

    elif action == 'create':
        if len(sys.argv) < 3:
            print("Erreur: URL manquante")
            print("Usage: python setup_webhook.py create <URL_NGROK>")
            return
        url = sys.argv[2]
        create_webhook(url)

    elif action == 'delete':
        if len(sys.argv) < 3:
            print("Erreur: ID manquant")
            print("Usage: python setup_webhook.py delete <WEBHOOK_ID>")
            return
        webhook_id = sys.argv[2]
        delete_webhook(webhook_id)

    else:
        print(f"Action inconnue: {action}")


if __name__ == '__main__':
    main()
