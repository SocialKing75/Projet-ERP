"""
Async HTTP client for the QR Code FastAPI service deployed on Vercel.

Endpoints from: A- QRCODE DYNAMIQUE/backend/app/routes_qr.py
"""

import logging

import httpx

from config import settings

logger = logging.getLogger("chef.clients.qrcode")


class QRCodeClient:

    def __init__(self):
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=settings.QRCODE_BASE_URL.rstrip("/"),
                headers={"Authorization": f"Bearer {settings.QRCODE_ADMIN_TOKEN}"},
                timeout=30.0,
            )
        return self._client

    async def create(
        self,
        title: str,
        content: str,
        is_dynamic: bool = True,
    ) -> dict:
        """
        POST /api/qrcodes/
        Returns {"id": "...", "slug": "..."}
        """
        resp = await self.client.post(
            "/api/qrcodes/",
            json={"title": title, "content": content, "is_dynamic": is_dynamic},
        )
        resp.raise_for_status()
        data = resp.json()
        logger.info("QR cree : id=%s slug=%s", data["id"], data["slug"])
        return data

    async def update(self, qrcode_id: str, content: str) -> dict:
        """
        PATCH /api/qrcodes/{qrcode_id}
        Updates the destination URL of a dynamic QR code.
        """
        resp = await self.client.patch(
            f"/api/qrcodes/{qrcode_id}",
            json={"content": content},
        )
        resp.raise_for_status()
        data = resp.json()
        logger.info("QR mis a jour : id=%s -> %s", qrcode_id, content[:80])
        return data

    def get_redirect_url(self, slug: str) -> str:
        """Build the public redirect URL for a QR code slug."""
        return f"{settings.QRCODE_BASE_URL.rstrip('/')}/q/{slug}"

    def get_image_url(self, slug: str) -> str:
        """Build the URL to download the QR code image."""
        return f"{settings.QRCODE_BASE_URL.rstrip('/')}/api/qrcodes/{slug}/image"

    async def download_image(self, qrcode_id: str) -> bytes:
        """Download the QR code image as PNG bytes. Uses ObjectId, not slug."""
        resp = await self.client.get(f"/api/qrcodes/{qrcode_id}/image")
        resp.raise_for_status()
        return resp.content

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
