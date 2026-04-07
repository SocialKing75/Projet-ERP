"""
Client pour l'API locale Fidealis (Node.js sur localhost:3001).
"""

from __future__ import annotations

import logging
import re
import unicodedata

import httpx

from backend.config import settings

logger = logging.getLogger("chef.integrations.fidealis")


class FidealisLocalClient:

    def __init__(self):
        self._base_url = settings.FIDEALIS_LOCAL_API_URL.rstrip("/")
        self._client = httpx.AsyncClient(timeout=60.0)

    async def search_dossier(
        self,
        address: str = "",
        zip_code: str = "",
        city: str = "",
    ) -> dict | None:
        """
        Cherche un dossier par adresse. Retourne le meilleur match ou None.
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

        logger.warning("Aucun dossier Fidealis pour: %s", address)
        return None

    async def _fetch_dossiers(self, term: str) -> list[dict]:
        params = {"search": term, "length": "100"}
        resp = await self._client.get(f"{self._base_url}/api/dossiers", params=params)
        resp.raise_for_status()
        return resp.json().get("aaData", [])

    def _get_search_terms(self, address: str, city: str) -> list[str]:
        terms = self._extract_keywords(address)
        if not terms and city:
            terms = self._extract_keywords(city)
        return terms

    def _extract_keywords(self, text: str) -> list[str]:
        if not text:
            return []
        stop = {
            "rue", "avenue", "boulevard", "place", "allee", "impasse", "chemin",
            "route", "passage", "square", "cours", "quai", "de", "du", "des",
            "la", "le", "les", "l", "d", "et", "a", "au", "aux",
        }
        words = [
            w for w in self._normalize(text).split()
            if w not in stop and not (w.isdigit() and int(w) < 100) and len(w) > 2
        ]
        words.sort(key=len, reverse=True)
        return words

    def _find_matching_dossier(
        self, dossiers: list[dict], norm_address: str, norm_zip: str
    ) -> dict | None:
        for d in dossiers:
            d_addr = self._normalize(d.get("address", "") or d.get("name", ""))
            if norm_address and self._address_matches(norm_address, d_addr):
                return self._to_result(d)
            if norm_zip and norm_zip in d_addr:
                return self._to_result(d)
        return None

    def _address_matches(self, norm: str, d_addr: str) -> bool:
        words = set(norm.split())
        d_words = set(d_addr.split())
        common = [w for w in words & d_words if len(w) > 2 or w.isdigit()]
        return len(common) >= 2

    def _to_result(self, d: dict) -> dict:
        return {
            "id": d.get("ID"),
            "name": d.get("name"),
            "address": d.get("address"),
            "city": d.get("city"),
            "zip_code": d.get("zip_code"),
            "current_step": d.get("current_step"),
            "deposit_id": d.get("deposit_ID"),
        }

    async def extract_qr_url(self, deposit_id: str) -> str | None:
        """Extrait l'URL QR du PDF Fidealis via l'API locale."""
        if not deposit_id:
            return None
        try:
            resp = await self._client.get(
                f"{self._base_url}/api/extract-qr-url",
                params={"depotId": deposit_id},
            )
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.json().get("url")
        except httpx.TimeoutException:
            logger.error("Timeout Fidealis QR pour deposit_id: %s", deposit_id)
            return None
        except Exception as e:
            logger.error("Erreur Fidealis QR: %s", e)
            return None

    def _normalize(self, s: str) -> str:
        s = unicodedata.normalize("NFD", s.lower())
        s = "".join(c for c in s if unicodedata.category(c) != "Mn")
        s = re.sub(r"[^a-z0-9]+", " ", s)
        return " ".join(s.split())

    async def close(self):
        await self._client.aclose()


fidealis_client = FidealisLocalClient()
