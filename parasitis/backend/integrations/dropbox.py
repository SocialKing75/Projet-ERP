"""
Client Dropbox SDK.
"""

import logging

import dropbox
from dropbox.files import WriteMode

from backend.config import settings

logger = logging.getLogger("chef.integrations.dropbox")


class DropboxService:

    def __init__(self):
        self._client: dropbox.Dropbox | None = None

    @property
    def client(self) -> dropbox.Dropbox:
        if self._client is None:
            self._client = dropbox.Dropbox(
                oauth2_refresh_token=settings.DROPBOX_REFRESH_TOKEN,
                app_key=settings.DROPBOX_APP_KEY,
                app_secret=settings.DROPBOX_APP_SECRET,
            )
        return self._client

    def upload_file(self, local_path: str, dropbox_path: str, overwrite: bool = True):
        mode = WriteMode.overwrite if overwrite else WriteMode.add
        logger.info("Dropbox upload: %s -> %s", local_path, dropbox_path)
        with open(local_path, "rb") as f:
            metadata = self.client.files_upload(
                f.read(),
                dropbox_path,
                mode=mode,
                autorename=True,
            )
        logger.info("Dropbox OK: %s (%d octets)", metadata.path_display, metadata.size)
        return metadata

    def upload_bytes(self, data: bytes, dropbox_path: str, overwrite: bool = True):
        mode = WriteMode.overwrite if overwrite else WriteMode.add
        logger.info("Dropbox upload bytes: %s (%d octets)", dropbox_path, len(data))
        metadata = self.client.files_upload(data, dropbox_path, mode=mode, autorename=True)
        logger.info("Dropbox OK: %s", metadata.path_display)
        return metadata

    def get_shared_link(self, dropbox_path: str) -> str:
        """Retourne ou crée un lien partagé pour le fichier."""
        try:
            result = self.client.sharing_create_shared_link_with_settings(dropbox_path)
            return result.url
        except dropbox.exceptions.ApiError as e:
            if "shared_link_already_exists" in str(e):
                links = self.client.sharing_list_shared_links(path=dropbox_path).links
                if links:
                    return links[0].url
            raise


dropbox_service = DropboxService()
