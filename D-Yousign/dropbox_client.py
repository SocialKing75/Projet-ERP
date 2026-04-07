import logging
import dropbox
from dropbox.files import FileMetadata
import config

logger = logging.getLogger(__name__)


def _get_client() -> dropbox.Dropbox:
    if config.DROPBOX_REFRESH_TOKEN:
        return dropbox.Dropbox(
            oauth2_refresh_token=config.DROPBOX_REFRESH_TOKEN,
            app_key=config.DROPBOX_APP_KEY,
            app_secret=config.DROPBOX_APP_SECRET,
        )
    return dropbox.Dropbox(oauth2_access_token=config.DROPBOX_ACCESS_TOKEN)


def list_pdf_files(folder: str) -> list[FileMetadata]:
    dbx = _get_client()
    result = dbx.files_list_folder(folder)
    files = [
        entry
        for entry in result.entries
        if isinstance(entry, FileMetadata) and entry.name.lower().endswith(".pdf")
    ]
    while result.has_more:
        result = dbx.files_list_folder_continue(result.cursor)
        files.extend(
            entry
            for entry in result.entries
            if isinstance(entry, FileMetadata) and entry.name.lower().endswith(".pdf")
        )
    return files


def download_file(dropbox_path: str, local_path: str) -> None:
    dbx = _get_client()
    dbx.files_download_to_file(local_path, dropbox_path)
    logger.info("Téléchargé depuis Dropbox : %s -> %s", dropbox_path, local_path)


def upload_file(local_path: str, dropbox_path: str) -> None:
    dbx = _get_client()
    with open(local_path, "rb") as f:
        dbx.files_upload(
            f.read(),
            dropbox_path,
            mode=dropbox.files.WriteMode.overwrite,
        )
    logger.info("Uploadé vers Dropbox : %s -> %s", local_path, dropbox_path)
