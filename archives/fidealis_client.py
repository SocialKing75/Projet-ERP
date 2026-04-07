"""
Python client for the Fidealis session-based API.

Replicates the authentication flow and dossier search from
C - API fidealis/server.js (fidealisLogin + fetchDossiers + extractQrUrl).
"""

import logging
import re

import httpx

from config import settings

logger = logging.getLogger("chef.clients.fidealis")


class FidealisClient:

    def __init__(self):
        self._base_url = settings.FIDEALIS_API_URL
        self._session_cookie: str | None = None
        self._client = httpx.AsyncClient(timeout=30.0, follow_redirects=False)

    # ── Authentication ──

    async def login(self) -> bool:
        """
        Session-based login via POST form to /login.
        Mirrors C - API fidealis/server.js fidealisLogin() (lines 21-44).
        """
        resp = await self._client.post(
            f"{self._base_url}/login",
            data={
                "submit": "login_form",
                "login": settings.FIDEALIS_LOGIN,
                "password": settings.FIDEALIS_PASSWORD,
                "rememberMe": "on",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        cookies = resp.headers.get_list("set-cookie")
        if cookies:
            self._session_cookie = "; ".join(
                c.split(";")[0] for c in cookies
            )

        if resp.status_code in (200, 302):
            check = await self._client.get(
                f"{self._base_url}/dossiers",
                headers={"Cookie": self._session_cookie or ""},
            )
            if check.status_code == 200:
                logger.info("Auth Fidealis OK")
                return True

        logger.error("Auth Fidealis ECHEC")
        return False

    async def _ensure_session(self):
        if not self._session_cookie:
            if not await self.login():
                raise RuntimeError("Authentification Fidealis echouee")

    # ── Dossier search ──

    async def search_dossier(
        self,
        name: str = "",
        address: str = "",
        zip_code: str = "",
        city: str = "",
    ) -> dict | None:
        """
        Search for a dossier by name/address.
        Mirrors server.js fetchDossiers() (lines 47-108).
        Returns first matching dossier dict or None.
        """
        await self._ensure_session()

        # Build DataTables-style form data
        form_data: dict[str, str] = {
            "filetype": "json",
            "draw": "1",
            "start": "0",
            "length": "50",
        }

        col_names = [
            "ID", "date", "actions", "name",
            "address", "city", "zip_code", "current_step",
        ]
        for i, col in enumerate(col_names):
            form_data[f"columns[{i}][data]"] = col
            form_data[f"columns[{i}][name]"] = ""
            form_data[f"columns[{i}][searchable]"] = "true"
            form_data[f"columns[{i}][orderable]"] = "true"
            form_data[f"columns[{i}][search][value]"] = ""
            form_data[f"columns[{i}][search][regex]"] = "false"

        form_data["order[0][column]"] = "0"
        form_data["order[0][dir]"] = "desc"

        # Prioritize address for search (reliable common key with reports)
        search_term = address or name
        if search_term:
            form_data["search[value]"] = search_term

        resp = await self._client.post(
            f"{self._base_url}/dossiers",
            data=form_data,
            headers={
                "Cookie": self._session_cookie or "",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )

        # Handle session expiry (redirect = re-auth)
        if resp.status_code == 302:
            self._session_cookie = None
            await self._ensure_session()
            return await self.search_dossier(name=name, address=address)

        data = resp.json()
        dossiers = data.get("aaData", [])

        if not dossiers:
            return None

        # Find best match - prioritize address matching (common key with reports)
        def normalize(s: str) -> str:
            """Normalize for comparison: lowercase, no accents, strip punctuation."""
            import unicodedata
            s = unicodedata.normalize("NFD", s.lower())
            s = "".join(c for c in s if unicodedata.category(c) != "Mn")
            s = re.sub(r"[^a-z0-9]+", " ", s)
            return " ".join(s.split())

        norm_address = normalize(address) if address else ""
        norm_name = normalize(name) if name else ""
        norm_zip = normalize(zip_code) if zip_code else ""
        norm_city = normalize(city) if city else ""

        for d in dossiers:
            d_address = normalize(d.get("address", ""))
            d_name = normalize(d.get("name", ""))
            d_zip = normalize(d.get("zip_code", ""))
            d_city = normalize(d.get("city", ""))

            # Priority 1: Match by address (the reliable common key)
            if norm_address and norm_address in d_address:
                qr_url = self._extract_qr_url(d)
                return {
                    "id": d.get("ID"),
                    "name": d.get("name"),
                    "address": d.get("address"),
                    "city": d.get("city"),
                    "zip_code": d.get("zip_code"),
                    "current_step": d.get("current_step"),
                    "qr_url": qr_url,
                }

            # Priority 2: Fallback to name match
            if norm_name and norm_name in d_name:
                qr_url = self._extract_qr_url(d)
                return {
                    "id": d.get("ID"),
                    "name": d.get("name"),
                    "address": d.get("address"),
                    "city": d.get("city"),
                    "zip_code": d.get("zip_code"),
                    "current_step": d.get("current_step"),
                    "qr_url": qr_url,
                }

            # Priority 3: Zip + city match (useful when address differs)
            if norm_zip and norm_zip == d_zip:
                if not norm_city or (norm_city and norm_city in d_city):
                    qr_url = self._extract_qr_url(d)
                    return {
                        "id": d.get("ID"),
                        "name": d.get("name"),
                        "address": d.get("address"),
                        "city": d.get("city"),
                        "zip_code": d.get("zip_code"),
                        "current_step": d.get("current_step"),
                        "qr_url": qr_url,
                    }

        return None

    # ── QR URL extraction ──

    def _extract_qr_url(self, dossier: dict) -> str | None:
        """
        Extract verification/horodatage URL from the dossier actions HTML.
        Mirrors server.js extractQrUrl() (lines 112-126).
        """
        actions = dossier.get("actions", "")

        # Priority 1: verification-empreinte URL
        match = re.search(
            r"verification-empreinte\?submit=verification&depotIDEncrypted=([^\"'\s]+)",
            actions,
        )
        if match:
            return (
                f"{self._base_url}/verification-empreinte"
                f"?submit=verification&depotIDEncrypted={match.group(1)}"
            )

        # Priority 2: horodatage URL
        match = re.search(
            r"horodatage-dossier\?dossierIDHash=([a-f0-9]+)", actions
        )
        if match:
            return (
                f"{self._base_url}/horodatage-dossier"
                f"?dossierIDHash={match.group(1)}"
            )

        return None

    async def close(self):
        await self._client.aclose()
