from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()


class Settings(BaseSettings):
    # Kizeo Forms API
    KIZEO_API_URL: str = "https://www.kizeoforms.com/rest/v3"
    KIZEO_TOKEN: str = ""
    KIZEO_FORM_IDS: list[str] = []

    # Dropbox
    DROPBOX_APP_KEY: str = ""
    DROPBOX_APP_SECRET: str = ""
    DROPBOX_ACCESS_TOKEN: str = ""
    DROPBOX_REFRESH_TOKEN: str = ""
    DROPBOX_UPLOAD_FOLDER: str = "/Application/Dossier-test/Dossier-test-qrcode"

    # Monday.com API
    MONDAY_API_KEY: str = ""
    MONDAY_BOARD_ID: str = ""
    MONDAY_API_URL: str = "https://api.monday.com/v2"

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "console"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
