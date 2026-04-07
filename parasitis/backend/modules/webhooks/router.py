"""
Webhooks router.

POST /webhook/monday  — Phase A (déclenché par Monday.com)
POST /webhook/kizeo   — Phase B (déclenché par Kizeo Forms)
GET  /webhook/kizeo   — Challenge de vérification Kizeo
"""

from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from backend.common import get_logger
from backend.config import settings
from backend.integrations.kizeo import kizeo_service
from backend.integrations.monday import monday_client
from backend.modules.webhooks.orchestrator import run_phase_b
from backend.services import state

logger = get_logger("chef.webhooks")

router = APIRouter(prefix="/webhook", tags=["Webhooks"])


# ═══════════════════════════════════════════
# Phase A — Webhook Monday
# ═══════════════════════════════════════════

@router.post("/monday")
async def webhook_monday(request: Request):
    """
    Reçoit le webhook Monday.com.
    1. Challenge de vérification : retourne immédiatement {"challenge": ...}
    2. Événement item : fetch données Monday, sauvegarde état waiting
    """
    body = await request.json()

    # Vérification challenge Monday
    if "challenge" in body:
        return JSONResponse({"challenge": body["challenge"]})

    event = body.get("event", {})
    item_id = str(event.get("pulseId", ""))
    board_id = str(event.get("boardId", settings.MONDAY_BOARD_ID))

    if not item_id:
        logger.warning("Webhook Monday: pas d'item_id dans le payload")
        return JSONResponse({"status": "ignored"})

    logger.info("Phase A declenche: item=%s board=%s", item_id, board_id)

    try:
        item = monday_client.get_item(item_id)
        cols = monday_client.parse_columns(item)

        # Extraire adresse depuis les colonnes courantes
        address = (
            cols.get("adresse") or cols.get("address") or
            cols.get("adresse_chantier") or ""
        )
        city = cols.get("ville") or cols.get("city") or ""
        zip_code = (
            cols.get("code_postal") or cols.get("cp") or
            cols.get("zip_code") or ""
        )

        state.save_waiting(item_id, {
            "board_id": board_id,
            "name": item.get("name", ""),
            "address": address,
            "city": city,
            "zip_code": zip_code,
            "kizeo_ref": item_id,  # La référence à saisir dans Kizeo
        })

        # URL Kizeo pré-remplie (champ référence = item_id Monday)
        kizeo_url = (
            f"https://www.kizeoforms.com/form/fill/{settings.KIZEO_FORM_ID}"
            f"?field_{settings.KIZEO_REF_FIELD_ID}={item_id}"
        )
        logger.info("Phase A OK: item=%s | Kizeo URL: %s", item_id, kizeo_url)

    except Exception as e:
        logger.error("Phase A erreur pour item %s: %s", item_id, e)

    return JSONResponse({"status": "ok"})


# ═══════════════════════════════════════════
# Phase B — Webhook Kizeo
# ═══════════════════════════════════════════

class KizeoWebhookPayload(BaseModel):
    form_id: str
    data_id: str


@router.get("/kizeo")
async def webhook_kizeo_challenge(request: Request):
    """Challenge de vérification Kizeo (GET)."""
    return JSONResponse({"status": "ok"})


@router.post("/kizeo")
async def webhook_kizeo(payload: KizeoWebhookPayload, background_tasks: BackgroundTasks):
    """
    Reçoit le webhook Kizeo, lance Phase B en arrière-plan.
    Répond immédiatement 200 pour éviter le timeout Kizeo.
    """
    logger.info(
        "Phase B recu: form=%s data=%s",
        payload.form_id, payload.data_id,
    )
    background_tasks.add_task(run_phase_b, payload.form_id, payload.data_id)
    return JSONResponse({"status": "accepted"})
