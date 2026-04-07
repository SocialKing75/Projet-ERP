import httpx
import structlog

from config import settings

logger = structlog.get_logger(__name__)


class KizeoService:
    """Service for interacting with Kizeo Forms REST API v3."""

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
        """Fetch all forms the user has access to."""
        logger.info("kizeo_fetch_forms")

        response = self.client.get("/forms")
        response.raise_for_status()
        data = response.json()

        forms = data.get("forms", [])
        logger.info("kizeo_fetch_forms_done", count=len(forms))
        return forms

    def get_unread_data(self, form_id: str) -> list[dict]:
        """Fetch unread (new) data entries for a given form."""
        logger.info("kizeo_fetch_unread", form_id=form_id)

        response = self.client.get(f"/forms/{form_id}/data/unread")
        response.raise_for_status()
        data = response.json()

        entries = data.get("data", [])
        logger.info("kizeo_fetch_unread_done", form_id=form_id, count=len(entries))
        return entries

    def get_recent_data(self, form_id: str, limit: int = 10) -> list[dict]:
        """Fetch the most recent data entries for a given form."""
        logger.info("kizeo_fetch_recent", form_id=form_id, limit=limit)

        # GET /forms/{form_id}/data usually returns data sorted by descent date
        response = self.client.get(f"/forms/{form_id}/data")
        response.raise_for_status()
        data = response.json()

        entries = data.get("data", [])[:limit]
        logger.info("kizeo_fetch_recent_done", form_id=form_id, count=len(entries))
        return entries

    def get_exports(self, form_id: str) -> list[dict]:
        """Fetch available export templates for a given form."""
        logger.info("kizeo_fetch_exports", form_id=form_id)

        response = self.client.get(f"/forms/{form_id}/exports")
        response.raise_for_status()
        data = response.json()

        exports = data.get("exports", [])
        logger.info("kizeo_fetch_exports_done", form_id=form_id, count=len(exports))
        return exports

    def export_pdf(self, form_id: str, data_id: str, export_id: str | None = None) -> bytes:
        """Export a form data entry as a PDF (custom or standard)."""
        logger.info("kizeo_export_pdf", form_id=form_id, data_id=data_id, export_id=export_id)

        if export_id and export_id != "standard_pdf":
            url = f"/forms/{form_id}/data/{data_id}/exports/{export_id}/pdf"
        else:
            url = f"/forms/{form_id}/data/{data_id}/pdf"

        response = self.client.get(url, timeout=120.0)
        response.raise_for_status()

        logger.info(
            "kizeo_export_pdf_done",
            form_id=form_id,
            data_id=data_id,
            size=len(response.content),
        )
        return response.content

    def mark_as_read(self, form_id: str, data_ids: list[str]) -> None:
        """Mark data entries as read in Kizeo."""
        logger.info("kizeo_mark_read", form_id=form_id, count=len(data_ids))

        response = self.client.post(
            f"/forms/{form_id}/markasreadbyaction",
            json={"data_ids": data_ids},
        )
        response.raise_for_status()

        logger.info("kizeo_mark_read_done", form_id=form_id)

    def get_form_details(self, form_id: str) -> dict:
        """Fetch full details and structure of a specific form."""
        logger.info("kizeo_fetch_form_details", form_id=form_id)
        response = self.client.get(f"/forms/{form_id}")
        response.raise_for_status()
        return response.json().get("form", {})

    def get_users(self) -> list[dict]:
        """Fetch all users in the Kizeo account."""
        logger.info("kizeo_fetch_users")
        response = self.client.get("/users")
        response.raise_for_status()
        return response.json().get("users", [])

    def get_data_page(self, form_id: str, offset: int = 0, limit: int = 50) -> list[dict]:
        """Fetch a specific page of data entries."""
        logger.info("kizeo_fetch_data_page", form_id=form_id, offset=offset, limit=limit)
        response = self.client.get(
            f"/forms/{form_id}/data",
            params={"offset": offset, "limit": limit}
        )
        response.raise_for_status()
        return response.json().get("data", [])

    def close(self):
        if self._client:
            self._client.close()
            self._client = None


kizeo_service = KizeoService()
