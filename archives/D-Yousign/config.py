import os
from dotenv import load_dotenv

load_dotenv()


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Variable d'environnement manquante : {name}")
    return value


# Dropbox
DROPBOX_APP_KEY = _required("DROPBOX_APP_KEY")
DROPBOX_APP_SECRET = _required("DROPBOX_APP_SECRET")
DROPBOX_REFRESH_TOKEN = os.getenv("DROPBOX_REFRESH_TOKEN", "")
DROPBOX_ACCESS_TOKEN = os.getenv("DROPBOX_ACCESS_TOKEN", "")

# YouSign
YOUSIGN_API_KEY = _required("YOUSIGN_API_KEY")
YOUSIGN_ENV = os.getenv("YOUSIGN_ENV", "sandbox")
YOUSIGN_BASE_URL = (
    "https://api.yousign.app/v3"
    if YOUSIGN_ENV == "production"
    else "https://api-sandbox.yousign.app/v3"
)

# Signataire
SIGNER_FIRST_NAME = _required("SIGNER_FIRST_NAME")
SIGNER_LAST_NAME = _required("SIGNER_LAST_NAME")
SIGNER_EMAIL = _required("SIGNER_EMAIL")
SIGNER_PHONE = os.getenv("SIGNER_PHONE", "")

# Position du champ signature
SIGNATURE_PAGE = int(os.getenv("SIGNATURE_PAGE", "1"))
SIGNATURE_X = int(os.getenv("SIGNATURE_X", "200"))
SIGNATURE_Y = int(os.getenv("SIGNATURE_Y", "600"))
SIGNATURE_WIDTH = int(os.getenv("SIGNATURE_WIDTH", "200"))
SIGNATURE_HEIGHT = int(os.getenv("SIGNATURE_HEIGHT", "60"))

# Dossiers Dropbox
DROPBOX_FOLDER_TO_SIGN = os.getenv("DROPBOX_FOLDER_TO_SIGN", "/A signer")
DROPBOX_FOLDER_SIGNED = os.getenv("DROPBOX_FOLDER_SIGNED", "/Signés")

# Intervalles de polling
POLL_INTERVAL_DROPBOX = int(os.getenv("POLL_INTERVAL_DROPBOX", "60"))
POLL_INTERVAL_YOUSIGN = int(os.getenv("POLL_INTERVAL_YOUSIGN", "120"))
