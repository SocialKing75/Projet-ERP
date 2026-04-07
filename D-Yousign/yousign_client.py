import logging
import requests
import config

logger = logging.getLogger(__name__)

_HEADERS = {
    "Authorization": f"Bearer {config.YOUSIGN_API_KEY}",
}


def _url(path: str) -> str:
    return f"{config.YOUSIGN_BASE_URL}{path}"


# --- Electronic Seal (automatique, sans intervention humaine) ---

def upload_seal_document(pdf_path: str, filename: str) -> dict:
    with open(pdf_path, "rb") as f:
        resp = requests.post(
            _url("/electronic_seal_documents"),
            headers=_HEADERS,
            files={"file": (filename, f, "application/pdf")},
        )
    resp.raise_for_status()
    data = resp.json()
    logger.info("Document uploadé pour cachet : %s (doc_id=%s)", filename, data["id"])
    return data


def create_seal(document_id: str) -> dict:
    payload = {
        "document_id": document_id,
        "fields": [
            {
                "type": "seal",
                "page": config.SIGNATURE_PAGE,
                "x": config.SIGNATURE_X,
                "y": config.SIGNATURE_Y,
                "width": config.SIGNATURE_WIDTH,
                "height": config.SIGNATURE_HEIGHT,
            }
        ],
    }
    resp = requests.post(
        _url("/electronic_seals"),
        headers={**_HEADERS, "Content-Type": "application/json"},
        json=payload,
    )
    resp.raise_for_status()
    data = resp.json()
    logger.info("Cachet électronique créé (seal_id=%s, status=%s)", data["id"], data.get("status"))
    return data


def get_seal_status(seal_id: str) -> dict:
    resp = requests.get(
        _url(f"/electronic_seals/{seal_id}"),
        headers=_HEADERS,
    )
    resp.raise_for_status()
    return resp.json()


def download_sealed_document(document_id: str, output_path: str) -> None:
    resp = requests.get(
        _url(f"/electronic_seal_documents/{document_id}/download"),
        headers=_HEADERS,
    )
    resp.raise_for_status()
    with open(output_path, "wb") as f:
        f.write(resp.content)
    logger.info("Document cacheté téléchargé : %s", output_path)
