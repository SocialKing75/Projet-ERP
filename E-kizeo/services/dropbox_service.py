import dropbox
from dropbox.files import FileMetadata, WriteMode
import structlog

from config import settings

logger = structlog.get_logger(__name__)


class DropboxService:
    """Service for uploading files to Dropbox."""

    def __init__(self):
        self._client: dropbox.Dropbox | None = None

    @property
    def client(self) -> dropbox.Dropbox:
        if self._client is None:
            self._client = dropbox.Dropbox(
                oauth2_access_token=settings.DROPBOX_ACCESS_TOKEN,
                oauth2_refresh_token=settings.DROPBOX_REFRESH_TOKEN,
                app_key=settings.DROPBOX_APP_KEY,
                app_secret=settings.DROPBOX_APP_SECRET,
            )
        return self._client

    def upload_file(
        self,
        local_path: str,
        dropbox_path: str,
        overwrite: bool = True,
    ) -> FileMetadata:
        """Upload a local file to Dropbox."""
        mode = WriteMode.overwrite if overwrite else WriteMode.add

        logger.info("dropbox_upload_start", destination=dropbox_path)

        with open(local_path, "rb") as f:
            metadata = self.client.files_upload(
                f.read(),
                dropbox_path,
                mode=mode,
                autorename=True,
            )

        logger.info(
            "dropbox_upload_done",
            path=metadata.path_display,
            size=metadata.size,
        )
        return metadata


dropbox_service = DropboxService()
