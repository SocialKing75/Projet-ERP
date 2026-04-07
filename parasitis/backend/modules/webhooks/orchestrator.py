"""
Orchestrateur Phase B — déclenché par webhook Kizeo.

Etapes :
  GARDE-FOU          Vérifie le champ VRAI/FAUX dans Kizeo
  3. export_kizeo_pdf
  4. generate_qrcodes  (+ insertion dans PDF)
  4b. insert_fidealis_url  (non-bloquant)
  5. certigna_seal
  6. upload_signed_pdf  (Dropbox + Monday)
  7. update_qrcodes
  8. notify
"""

import os
import tempfile
from pathlib import Path

from backend.common import get_logger

_RUNNING = "running"
_DONE = "done"
_EXPORT_KIZEO_PDF = "export_kizeo_pdf"

from backend.config import settings
from backend.integrations import certigna, fidealis, monday, qrcode
from backend.integrations.dropbox import dropbox_service
from backend.integrations.kizeo import kizeo_service
from backend.modules.workflows.service import workflow_service
from backend.services import notifier, pdf, state

logger = get_logger("chef.orchestrator")


async def run_phase_b(form_id: str, data_id: str) -> None:
    """
    Point d'entrée Phase B. Appelé en BackgroundTask depuis le router.
    """
    item_id = "?"
    item_name = "Inconnu"

    try:
        # ── Corrélation Kizeo → Monday ──
        kizeo_data = kizeo_service.get_data_entry(form_id, data_id)
        fields = kizeo_data.get("fields", kizeo_data)

        kizeo_ref = _get_field(fields, settings.KIZEO_REF_FIELD_ID)
        waiting = (
            state.find_waiting_by_ref(kizeo_ref) if kizeo_ref
            else state.find_any_waiting()
        )

        if not waiting:
            logger.error(
                "Phase B: aucun workflow en attente pour ref=%s form=%s data=%s",
                kizeo_ref, form_id, data_id,
            )
            return

        item_id = waiting["item_id"]
        board_id = waiting.get("board_id", settings.MONDAY_BOARD_ID)
        item_name = waiting.get("name", item_id)
        address = waiting.get("address", "")
        city = waiting.get("city", "")
        zip_code = waiting.get("zip_code", "")

        logger.info("Phase B demarre: item=%s (%s)", item_id, item_name)

        # ── GARDE-FOU ──
        guard = _get_field(fields, settings.KIZEO_GUARD_FIELD)
        if guard and guard.lower() in ("false", "non", "0", "faux"):
            logger.warning("Garde-fou FAUX: workflow annule pour %s", item_id)
            state.delete_waiting(item_id)
            return

        # ── Étape 3 : export PDF Kizeo ──
        _step(item_id, _EXPORT_KIZEO_PDF, _RUNNING)
        pdf_bytes = kizeo_service.export_pdf(form_id, data_id, settings.KIZEO_EXPORT_NAME or None)
        _step(item_id, _EXPORT_KIZEO_PDF, _DONE)

        # ── Étape 4 : QR codes ──
        _step(item_id, "generate_qrcodes", _RUNNING)
        placeholder = f"https://parasitis.app/workflow/{item_id}"
        qr1 = await qrcode.qrcode_client.create(f"QR1_{item_id}", placeholder)
        qr2 = await qrcode.qrcode_client.create(f"QR2_{item_id}", placeholder)
        qr1_img = await qrcode.qrcode_client.download_image(qr1["id"])
        qr2_img = await qrcode.qrcode_client.download_image(qr2["id"])
        pdf_bytes = pdf.insert_qrcode(pdf_bytes, qr1_img, page_num=0)
        pdf_bytes = pdf.insert_qrcode(pdf_bytes, qr2_img, page_num=-1, rect=pdf.QR_RECT_LAST)
        _step(item_id, "generate_qrcodes", _DONE)

        # ── Étape 4b : URL Fidealis (non-bloquant) ──
        _step(item_id, "insert_fidealis_url", _RUNNING)
        try:
            fidealis_result = await fidealis.fidealis_client.search_dossier(
                address=address, zip_code=zip_code, city=city
            )
            if fidealis_result:
                deposit_id = fidealis_result.get("deposit_id")
                fidealis_url = (
                    await fidealis.fidealis_client.extract_qr_url(deposit_id)
                    if deposit_id else None
                )
                if fidealis_url:
                    pdf_bytes = pdf.insert_hyperlink(pdf_bytes, fidealis_url)
            _step(item_id, "insert_fidealis_url", _DONE)
        except Exception as e:
            logger.warning("Fidealis non-bloquant: %s", e)
            _step(item_id, "insert_fidealis_url", _DONE)  # non-bloquant

        # ── Étape 5 : Certigna ──
        _step(item_id, "certigna_seal", _RUNNING)
        filename = f"{item_name}_{item_id}.pdf"
        sealed_bytes = certigna.seal_pdf(pdf_bytes, filename)
        _step(item_id, "certigna_seal", _DONE)

        # ── Étape 6 : Upload Dropbox + Monday ──
        _step(item_id, "upload_signed_pdf", _RUNNING)
        dropbox_path = f"{settings.DROPBOX_UPLOAD_FOLDER}/{filename}"

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(sealed_bytes)
            tmp_path = tmp.name

        try:
            meta = dropbox_service.upload_bytes(sealed_bytes, dropbox_path)
            dropbox_url = dropbox_service.get_shared_link(meta.path_display)
            monday.monday_client.upload_file_to_item(item_id, tmp_path)
        finally:
            os.unlink(tmp_path)

        _step(item_id, "upload_signed_pdf", _DONE)

        # ── Étape 7 : Mise à jour QR codes avec URL finale ──
        _step(item_id, "update_qrcodes", _RUNNING)
        await qrcode.qrcode_client.update(qr1["id"], dropbox_url)
        await qrcode.qrcode_client.update(qr2["id"], dropbox_url)
        _step(item_id, "update_qrcodes", _DONE)

        # ── Étape 8 : Notification (non-bloquant) ──
        _step(item_id, "notify", _RUNNING)
        notifier.send_success(item_name, item_id, dropbox_url)
        _step(item_id, "notify", _DONE)

        state.delete_waiting(item_id)
        logger.info("Phase B terminee avec succes: %s", item_id)

    except Exception as e:
        logger.exception("Phase B ECHEC: item=%s erreur=%s", item_id, e)
        notifier.send_error(item_name, item_id, "phase_b", str(e))


# ── Helpers ──

def _step(item_id: str, step: str, status: str, error: str | None = None) -> None:
    """Met à jour le step dans le workflow service (in-memory dashboard)."""
    try:
        # Crée le workflow s'il n'existe pas encore
        if not workflow_service.get_workflow(item_id):
            workflow_service.create_workflow(item_id, settings.MONDAY_BOARD_ID)
        workflow_service.update_workflow_step(item_id, step, status, error)
    except Exception:
        pass  # Ne jamais bloquer le workflow pour un problème de tracking


def _get_field(fields: dict, field_id: str) -> str:
    """Extrait la valeur d'un champ Kizeo (supporte plusieurs structures)."""
    val = fields.get(field_id)
    if isinstance(val, dict):
        return str(val.get("value", val.get("text", "")))
    return str(val) if val is not None else ""
