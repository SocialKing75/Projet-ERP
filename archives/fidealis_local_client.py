"""
Async client for the local Node API: "C - API fidealis".

Provides dossier search + QR URL extraction via the local service.
"""

from __future__ import annotations

import logging
import re
import unicodedata
import httpx
from config import settings

logger = logging.getLogger("chef.clients.fidealis_local")


class FidealisLocalClient:

    def __init__(self):
        self._base_url = settings.FIDEALIS_LOCAL_API_URL.rstrip("/")
        self._client = httpx.AsyncClient(timeout=60.0)  # Increased timeout for PDF extraction

    async def search_dossier(
        self,
        address: str = "",
        zip_code: str = "",
        city: str = "",
    ) -> dict | None:
        """
        Fetch dossiers from the local API and return the best match + QR URL.
        Uses smart keyword extraction since Fidealis API is strict with search.
        """
        search_terms = self._get_search_terms(address, city)
        norm_address = self._normalize(address) if address else ""
        norm_zip = self._normalize(zip_code) if zip_code else ""

        for term in search_terms:
            dossiers = await self._fetch_dossiers(term)
            if not dossiers:
                continue
            match = self._find_matching_dossier(dossiers, norm_address, norm_zip)
            if match:
                return match

        logger.warning(f"No Fidealis dossier found for address: {address}")
        return None

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract meaningful keywords for Fidealis search."""
        if not text:
            return []

        # Common French address words to skip
        stop_words = {
            "rue", "avenue", "boulevard", "place", "allee", "impasse", "chemin",
            "route", "passage", "square", "cours", "quai", "de", "du", "des",
            "la", "le", "les", "l", "d", "et", "a", "au", "aux"
        }

        # Normalize and split
        norm = self._normalize(text)
        words = norm.split()

        # Keep significant words (length > 2, not a stop word, not just a number < 100)
        keywords = []
        for w in words:
            if w in stop_words:
                continue
            if w.isdigit() and int(w) < 100:
                continue  # Skip house numbers
            if len(w) > 2:
                keywords.append(w)

        # Return keywords from longest to shortest (more specific first)
        keywords.sort(key=len, reverse=True)
        return keywords

    def _get_search_terms(self, address: str, city: str) -> list[str]:
        # Extract meaningful keywords from address (remove common words)
        search_terms = self._extract_keywords(address)
        if not search_terms and city:
            search_terms = self._extract_keywords(city)
        return search_terms

    async def _fetch_dossiers(self, term: str) -> list[dict]:
        logger.debug(f"Searching Fidealis with term: '{term}'")
        params = {"search": term, "length": "100"}
        resp = await self._client.get(
            f"{self._base_url}/api/dossiers", params=params
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("aaData", [])

    def _find_matching_dossier(
        self,
        dossiers: list[dict],
        norm_address: str,
        norm_zip: str,
    ) -> dict | None:
        for dossier in dossiers:
            if self._matches_dossier(dossier, norm_address, norm_zip):
                return self._to_result(dossier)
        return None

    def _matches_dossier(
        self,
        dossier: dict,
        norm_address: str,
        norm_zip: str,
    ) -> bool:
        d_address = self._normalize(dossier.get("address", "") or dossier.get("name", ""))

        # Check if key address parts match
        if norm_address and self._address_matches(norm_address, d_address):
            logger.info(
                f"Found Fidealis match: {dossier.get('ID')} - {dossier.get('address', '')}"
            )
            return True

        # Also check zip code if present in the dossier address
        if norm_zip and norm_zip in d_address:
            logger.info(f"Found Fidealis match by zip: {dossier.get('ID')}")
            return True

        return False

    def _address_matches(self, norm_address: str, d_address: str) -> bool:
        # Check if significant words from our address are in the dossier address
        addr_words = set(norm_address.split())
        d_addr_words = set(d_address.split())
        # Match if at least 2 significant words match (excluding numbers under 10)
        common = addr_words & d_addr_words
        significant = [w for w in common if len(w) > 2 or w.isdigit()]
        return len(significant) >= 2

    def _to_result(self, dossier: dict) -> dict:
        return {
            "id": dossier.get("ID"),
            "name": dossier.get("name"),
            "address": dossier.get("address"),
            "city": dossier.get("city"),
            "zip_code": dossier.get("zip_code"),
            "current_step": dossier.get("current_step"),
            "deposit_id": dossier.get("deposit_ID"),
        }

    def _normalize(self, s: str) -> str:
        s = unicodedata.normalize("NFD", s.lower())
        s = "".join(c for c in s if unicodedata.category(c) != "Mn")
        s = re.sub(r"[^a-z0-9]+", " ", s)
        return " ".join(s.split())

    async def extract_qr_url_from_pdf(self, deposit_id: str) -> str | None:
        """
        Extract the real QR code URL from the Fidealis PDF report.

        Uses the /api/extract-qr-url endpoint which:
        1. Downloads the PDF from Fidealis
        2. Rasterizes it to an image
        3. Scans for QR codes using jsQR
        4. Returns the decoded URL
        """
        if not deposit_id:
            logger.warning("No deposit_id provided for QR extraction")
            return None

        try:
            resp = await self._fetch_qr_url_response(deposit_id)
            return self._parse_qr_url_response(resp, deposit_id)

        except httpx.TimeoutException:
            logger.error(f"Timeout extracting QR URL for deposit_id: {deposit_id}")
            return None
        except Exception as e:
            logger.error(f"Error extracting QR URL: {e}")
            return None

    async def _fetch_qr_url_response(self, deposit_id: str) -> httpx.Response:
        logger.info(f"Extracting QR URL from PDF for deposit_id: {deposit_id}")
        return await self._client.get(
            f"{self._base_url}/api/extract-qr-url",
            params={"depotId": deposit_id},
        )

    def _parse_qr_url_response(
        self, resp: httpx.Response, deposit_id: str
    ) -> str | None:
        if resp.status_code == 404:
            logger.warning(
                f"No QR code found in PDF for deposit_id: {deposit_id}"
            )
            return None

        resp.raise_for_status()
        data = resp.json()

        url = data.get("url")
        if url:
            logger.info(f"Extracted QR URL from PDF: {url}")
            return url

        logger.warning(f"No URL in response for deposit_id: {deposit_id}")
        return None

    async def close(self) -> None:
        await self._client.aclose()
