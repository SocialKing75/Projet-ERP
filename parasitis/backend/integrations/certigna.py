"""
Horodatage de PDF via l'API Certigna (timestamp.dhimyotis.com).
Synchrone — retourne les bytes du PDF horodaté.
"""

import httpx
from backend.common import get_logger
from backend.config import settings

logger = get_logger("chef.integrations.certigna")


def seal_pdf(pdf_bytes: bytes, filename: str = "document.pdf") -> bytes:
    """
    Envoie le PDF à Certigna et retourne le PDF horodaté.

    Raises:
        httpx.HTTPStatusError: En cas d'erreur HTTP
        RuntimeError: Identifiants invalides, crédits épuisés, etc.
    """
    logger.info("Certigna horodatage: %s (%d octets)", filename, len(pdf_bytes))

    resp = httpx.post(
        url=settings.CERTIGNA_URL,
        auth=(settings.CERTIGNA_USERNAME, settings.CERTIGNA_PASSWORD),
        files={"file": (filename, pdf_bytes, "application/pdf")},
        timeout=60.0,
    )

    if resp.status_code == 200:
        logger.info("Certigna OK: %d octets retournes", len(resp.content))
        return resp.content
    elif resp.status_code == 401:
        raise RuntimeError("Certigna: echec authentification (verifiez CERTIGNA_USERNAME/PASSWORD)")
    elif resp.status_code == 402:
        raise RuntimeError("Certigna: credits epuises")
    elif resp.status_code == 400:
        raise RuntimeError("Certigna: requete incorrecte (format PDF invalide ?)")
    elif resp.status_code == 403:
        raise RuntimeError("Certigna: acces interdit")
    else:
        raise RuntimeError(f"Certigna: erreur inattendue ({resp.status_code}): {resp.text}")
