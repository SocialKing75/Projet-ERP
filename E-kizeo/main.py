import sys
import tempfile
from pathlib import Path

import structlog

from config import settings
from services.kizeo_service import kizeo_service
from services.dropbox_service import dropbox_service

logger = structlog.get_logger(__name__)


def process_entry(form_id: str, entry: dict, tmp_dir: Path, export_id: str | None = None) -> None:
    """Process a single Kizeo form entry: export and upload to Dropbox."""
    data_id = entry.get("_id") or entry.get("id")
    if not data_id:
        raise ValueError(f"Entry has no ID: {entry}")
    log = logger.bind(form_id=form_id, data_id=data_id)

    # 1 - Check for custom export ID
    if not export_id:
        log.info("step_check_exports_auto")
        exports = kizeo_service.get_exports(form_id)
        word_exports = [e for e in exports if e.get("type") == "word"]
        
        # Pick the first Word template, or the first available template as fallback
        if word_exports:
            export_id = word_exports[0].get("id")
            log.info("auto_selected_word_export", export_id=export_id, name=word_exports[0].get("name"))
        elif exports:
            export_id = exports[0].get("id")
            log.info("auto_selected_fallback_export", export_id=export_id)

    # 2 - Export PDF from Kizeo
    log.info("step_export_pdf", export_id=export_id)
    pdf_bytes = kizeo_service.export_pdf(form_id, data_id, export_id=export_id)
    
    # Use user name in filename if possible to distinguish exports
    raw_user_name = entry.get("_user_name") or entry.get("user_name") or "export"
    user_slug = str(raw_user_name).replace(" ", "_")
    pdf_path = tmp_dir / f"{user_slug}_{data_id}.pdf"
    pdf_path.write_bytes(pdf_bytes)

    # 3 - Upload PDF to Dropbox
    log.info("step_dropbox_upload")
    dropbox_dest = f"{settings.DROPBOX_UPLOAD_FOLDER}/{form_id}/{pdf_path.name}"
    dropbox_service.upload_file(str(pdf_path), dropbox_dest)

    # 4 - Mark as read in Kizeo
    kizeo_service.mark_as_read(form_id, [data_id])

    log.info("entry_done")


def process_single_entry(form_id: str, data_id: str, export_id: str | None = None) -> None:
    """Process a specific data entry (useful for webhooks or UI)."""
    with tempfile.TemporaryDirectory(prefix="kizeo_") as tmp:
        tmp_dir = Path(tmp)
        # Fetch a small page of data to find the entry details (like user name)
        entries = kizeo_service.get_data_page(form_id, limit=20)
        entry = next((e for e in entries if (e.get("_id") or e.get("id")) == data_id), None)
        
        if not entry:
            # Fallback if entry is old
            entry = {"_id": data_id, "_user_name": "manual"}
            
        process_entry(form_id, entry, tmp_dir, export_id=export_id)


def run(form_ids: list[str] | None = None, only_unread: bool = True, export_id: str | None = None) -> None:
    """Main pipeline: process unread or recent entries for given forms."""
    if form_ids is None:
        form_ids = settings.KIZEO_FORM_IDS

    if not form_ids:
        logger.error("no_forms_provided", hint="Provide form_ids or set KIZEO_FORM_IDS")
        return

    logger.info("pipeline_start", forms=form_ids, only_unread=only_unread, export_id=export_id)
    processed = 0
    errors = 0

    with tempfile.TemporaryDirectory(prefix="kizeo_") as tmp:
        tmp_dir = Path(tmp)

        for form_id in form_ids:
            try:
                if only_unread:
                    entries = kizeo_service.get_unread_data(form_id)
                else:
                    entries = kizeo_service.get_recent_data(form_id)
            except Exception:
                logger.exception("fetch_data_failed", form_id=form_id)
                errors += 1
                continue

            logger.info("form_entries_found", form_id=form_id, count=len(entries))

            for entry in entries:
                try:
                    process_entry(form_id, entry, tmp_dir, export_id=export_id)
                    processed += 1
                except Exception:
                    errors += 1
                    logger.exception(
                        "entry_processing_failed",
                        form_id=form_id,
                        data_id=entry.get("_id")
                    )

    logger.info("pipeline_done", processed=processed, errors=errors)


if __name__ == "__main__":
    run()
