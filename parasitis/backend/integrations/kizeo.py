"""
Client Kizeo Forms REST API v3.
"""

import logging

import httpx

from backend.config import settings

logger = logging.getLogger("chef.integrations.kizeo")


class KizeoService:

    def __init__(self):
        self._client: httpx.Client | None = None

    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                base_url=settings.KIZEO_API_URL,
                headers={"Authorization": settings.KIZEO_TOKEN},
                timeout=60.0,
            )
        return self._client

    def get_forms(self) -> list[dict]:
        resp = self.client.get("/forms")
        resp.raise_for_status()
        return resp.json().get("forms", [])

    def get_unread_data(self, form_id: str) -> list[dict]:
        resp = self.client.get(f"/forms/{form_id}/data/unread")
        resp.raise_for_status()
        return resp.json().get("data", [])

    def get_recent_data(self, form_id: str, limit: int = 10) -> list[dict]:
        resp = self.client.get(f"/forms/{form_id}/data")
        resp.raise_for_status()
        return resp.json().get("data", [])[:limit]

    def get_data_entry(self, form_id: str, data_id: str) -> dict:
        """Récupère une entrée complète avec tous ses champs."""
        resp = self.client.get(f"/forms/{form_id}/data/{data_id}")
        resp.raise_for_status()
        data = resp.json().get("data", {})
        # Si data est une liste, prendre le premier élément
        if isinstance(data, list):
            return data[0] if data else {}
        return data

    def get_exports(self, form_id: str) -> list[dict]:
        resp = self.client.get(f"/forms/{form_id}/exports")
        resp.raise_for_status()
        return resp.json().get("exports", [])

    def export_pdf(self, form_id: str, data_id: str, export_id: str | None = None) -> bytes:
        logger.info("Kizeo export PDF: form=%s data=%s export=%s", form_id, data_id, export_id)
        if export_id and export_id != "standard_pdf":
            url = f"/forms/{form_id}/data/{data_id}/exports/{export_id}/pdf"
        else:
            url = f"/forms/{form_id}/data/{data_id}/pdf"
        resp = self.client.get(url, timeout=120.0)
        resp.raise_for_status()
        logger.info("Kizeo PDF recu: %d octets", len(resp.content))
        return resp.content

    def mark_as_read(self, form_id: str, data_ids: list[str]) -> None:
        self.client.post(
            f"/forms/{form_id}/markasreadbyaction",
            json={"data_ids": data_ids},
        ).raise_for_status()

    def get_form_details(self, form_id: str) -> dict:
        resp = self.client.get(f"/forms/{form_id}")
        resp.raise_for_status()
        return resp.json().get("form", {})

    def get_users(self) -> list[dict]:
        resp = self.client.get("/users")
        resp.raise_for_status()
        return resp.json().get("users", [])

    def get_data_page(self, form_id: str, offset: int = 0, limit: int = 50) -> list[dict]:
        resp = self.client.get(
            f"/forms/{form_id}/data",
            params={"offset": offset, "limit": limit},
        )
        resp.raise_for_status()
        return resp.json().get("data", [])

    def close(self):
        if self._client:
            self._client.close()
            self._client = None


kizeo_service = KizeoService()
