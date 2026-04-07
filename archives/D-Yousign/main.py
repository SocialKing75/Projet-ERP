import logging
import os
import sys
import time

import config
import dropbox_client
import state_manager
import yousign_client

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TMP_DIR = os.path.join(BASE_DIR, "tmp")
os.makedirs(TMP_DIR, exist_ok=True)

# Logging : stdout + fichier
log_format = "%(asctime)s [%(levelname)s] %(name)s - %(message)s"
handlers = [
    logging.StreamHandler(sys.stdout),
    logging.FileHandler(os.path.join(BASE_DIR, "daemon.log"), encoding="utf-8"),
]
logging.basicConfig(level=logging.INFO, format=log_format, handlers=handlers)
logger = logging.getLogger("daemon")


def phase_a(state: dict) -> None:
    """Surveille /A signer, envoie les nouveaux PDFs pour cachet électronique."""
    logger.info("--- Phase A : scan de %s ---", config.DROPBOX_FOLDER_TO_SIGN)
    try:
        files = dropbox_client.list_pdf_files(config.DROPBOX_FOLDER_TO_SIGN)
    except Exception:
        logger.exception("Erreur lors du listing Dropbox")
        return

    for f in files:
        filename = f.name
        entry = state_manager.get_entry(state, filename)
        if entry is not None:
            continue

        logger.info("Nouveau fichier détecté : %s", filename)
        local_path = os.path.join(TMP_DIR, filename)
        try:
            dropbox_client.download_file(f.path_lower, local_path)

            doc = yousign_client.upload_seal_document(local_path, filename)
            document_id = doc["id"]

            seal = yousign_client.create_seal(document_id)
            seal_id = seal["id"]

            state_manager.set_entry(
                state, filename,
                status="submitted",
                seal_id=seal_id,
                document_id=document_id,
                dropbox_path=f.path_display,
            )
            logger.info("Cachet lancé : %s (seal=%s)", filename, seal_id)

        except Exception:
            logger.exception("Erreur lors du traitement de %s", filename)
            state_manager.set_entry(state, filename, status="error")
        finally:
            if os.path.exists(local_path):
                os.unlink(local_path)


def phase_b(state: dict) -> None:
    """Vérifie les cachets en cours, récupère les PDFs cachetés."""
    logger.info("--- Phase B : vérification des cachets ---")
    submitted = {
        name: entry
        for name, entry in state.items()
        if entry.get("status") == "submitted"
    }

    if not submitted:
        logger.info("Aucun cachet en attente")
        return

    for filename, entry in submitted.items():
        seal_id = entry["seal_id"]
        document_id = entry["document_id"]
        try:
            seal = yousign_client.get_seal_status(seal_id)
            status = seal.get("status", "")
            logger.info("Statut de %s : %s", filename, status)

            if status == "done":
                local_path = os.path.join(TMP_DIR, filename)
                try:
                    yousign_client.download_sealed_document(document_id, local_path)
                    dest = f"{config.DROPBOX_FOLDER_SIGNED}/{filename}"
                    dropbox_client.upload_file(local_path, dest)
                    state_manager.set_entry(state, filename, status="done")
                    logger.info("PDF cacheté déposé dans %s", dest)
                finally:
                    if os.path.exists(local_path):
                        os.unlink(local_path)

            elif status in ("error",):
                state_manager.set_entry(state, filename, status="error")
                logger.warning("Cachet %s pour %s : erreur", seal_id, filename)

        except Exception:
            logger.exception("Erreur lors de la vérification de %s", filename)


def main() -> None:
    logger.info("Démarrage du daemon Dropbox -> YouSign (cachet auto) -> Dropbox")
    logger.info("Dossier source : %s", config.DROPBOX_FOLDER_TO_SIGN)
    logger.info("Dossier destination : %s", config.DROPBOX_FOLDER_SIGNED)
    logger.info("Environnement YouSign : %s", config.YOUSIGN_ENV)
    logger.info(
        "Intervalles : Dropbox=%ds, YouSign=%ds",
        config.POLL_INTERVAL_DROPBOX,
        config.POLL_INTERVAL_YOUSIGN,
    )

    last_dropbox = 0.0
    last_yousign = 0.0

    while True:
        state = state_manager.load()
        now = time.time()

        if now - last_dropbox >= config.POLL_INTERVAL_DROPBOX:
            phase_a(state)
            last_dropbox = now

        if now - last_yousign >= config.POLL_INTERVAL_YOUSIGN:
            phase_b(state)
            last_yousign = now

        time.sleep(5)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Arrêt du daemon (Ctrl+C)")
