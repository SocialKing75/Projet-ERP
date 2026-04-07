"""
Python client for the Monday.com GraphQL API v2.

Replaces the Node.js server in B-Monday/backend/index.js.
Uses the same query patterns and Authorization header format.
"""

import json as json_lib
import logging

import httpx

from config import settings

logger = logging.getLogger("chef.clients.monday")


class MondayClient:

    def __init__(self):
        self._client = httpx.Client(
            base_url=settings.MONDAY_API_URL,
            headers={
                "Content-Type": "application/json",
                "Authorization": settings.MONDAY_API_TOKEN,
                "API-Version": "2023-10",
            },
            timeout=30.0,
        )

    def _query(self, query: str, variables: dict | None = None) -> dict:
        payload: dict = {"query": query}
        if variables:
            payload["variables"] = variables
        resp = self._client.post("", json=payload)
        resp.raise_for_status()
        data = resp.json()
        if data.get("errors"):
            raise RuntimeError(f"Monday GraphQL errors: {data['errors']}")
        return data.get("data", {})

    # ── Read ──

    def get_boards(self) -> list[dict]:
        q = "query { boards(limit: 100) { id name workspace { name } } }"
        return self._query(q).get("boards", [])

    def get_item(self, item_id: str) -> dict:
        q = (
            "query { items(ids: [%s]) { "
            "id name "
            "board { id name } "
            "column_values { id text value type column { title } } "
            "} }" % item_id
        )
        items = self._query(q).get("items", [])
        if not items:
            raise ValueError(f"Monday item {item_id} introuvable")
        return items[0]

    def parse_columns(self, item: dict) -> dict:
        """Extract a flat dict {column_title_lowercase: text_value}."""
        result = {"name": item.get("name", "")}
        for col in item.get("column_values", []):
            title = col.get("column", {}).get("title", col.get("id", ""))
            key = title.lower().replace(" ", "_")
            result[key] = col.get("text", "")
        return result

    # ── Write ──

    def upload_file_to_item(self, item_id: str, file_path: str, column_id: str = ""):
        """Upload a file to a Monday item (multipart GraphQL mutation)."""
        import os
        column_id = column_id or settings.MONDAY_FILES_COLUMN_ID
        mutation = (
            f'mutation add_file($file: File!) {{'
            f'add_file_to_column(item_id: {item_id}, column_id: "{column_id}", file: $file) '
            f'{{ id }}'
            f'}}'
        )
        upload_url = settings.MONDAY_API_URL.rstrip("/") + "/file"
        filename = os.path.basename(file_path)
        with open(file_path, "rb") as f:
            # Monday expects: query in form field, file in variables[file]
            resp = httpx.post(
                upload_url,
                headers={"Authorization": settings.MONDAY_API_TOKEN},
                files={
                    "query": (None, mutation),
                    "variables[file]": (filename, f, "application/pdf"),
                },
                timeout=120.0,
            )
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.error("Monday upload error: %s", resp.text)
            raise exc
        result = resp.json()
        if result.get("errors"):
            raise RuntimeError(f"Monday file upload error: {result['errors']}")
        logger.info("Fichier uploade sur Monday item %s", item_id)

    def update_column(
        self, board_id: str, item_id: str, column_id: str, value: str
    ):
        q = (
            "mutation { change_simple_column_value("
            "board_id: %s, item_id: %s, "
            'column_id: "%s", value: %s'
            ") { id } }" % (board_id, item_id, column_id, json_lib.dumps(value))
        )
        self._query(q)

    def close(self):
        self._client.close()
