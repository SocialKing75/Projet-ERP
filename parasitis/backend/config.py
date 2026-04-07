"""
Configuration centralisée pour Chef d'Orchestre ERP v3
"""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Charger .env
env_file = Path(__file__).parent.parent / ".env"
load_dotenv(env_file)


class Settings(BaseSettings):
    """Configuration principale"""
    
    # ── App Info ──
    APP_NAME: str = "Chef d'Orchestre ERP"
    APP_VERSION: str = "3.0.0"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # ── Server ──
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8080"))
    
    # ── Database ──
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./chef_erp.db"
    )
    ECHO_SQL: bool = DEBUG
    
    # ── JWT/Auth ──
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-prod")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24h
    
    # ── Monday.com Integration ──
    MONDAY_API_TOKEN: str = os.getenv("MONDAY_API_TOKEN", "")
    MONDAY_BOARD_ID: str = os.getenv("MONDAY_BOARD_ID", "")
    MONDAY_API_URL: str = "https://api.monday.com/graphql"
    
    # ── Kizeo Integration ──
    KIZEO_TOKEN: str = os.getenv("KIZEO_TOKEN", "")
    KIZEO_FORM_ID: str = os.getenv("KIZEO_FORM_ID", "")
    KIZEO_EXPORT_NAME: str = os.getenv("KIZEO_EXPORT_NAME", "")
    KIZEO_GUARD_FIELD: str = os.getenv("KIZEO_GUARD_FIELD", "choix")
    KIZEO_API_URL: str = "https://api.kizeoforms.com/v2"
    
    # ── YouSign Integration ──
    YOUSIGN_API_KEY: str = os.getenv("YOUSIGN_API_KEY", "")
    YOUSIGN_ENV: str = os.getenv("YOUSIGN_ENV", "sandbox")
    YOUSIGN_API_URL: str = os.getenv(
        "YOUSIGN_API_URL",
        "https://api.yousign.com" if os.getenv("YOUSIGN_ENV") == "production"
        else "https://staging-api.yousign.com"
    )
    
    # ── Dropbox Integration ──
    DROPBOX_APP_KEY: str = os.getenv("DROPBOX_APP_KEY", "")
    DROPBOX_APP_SECRET: str = os.getenv("DROPBOX_APP_SECRET", "")
    DROPBOX_REFRESH_TOKEN: str = os.getenv("DROPBOX_REFRESH_TOKEN", "")
    
    # ── QR Code Service ──
    QRCODE_BASE_URL: str = os.getenv("QRCODE_BASE_URL", "")
    QRCODE_ADMIN_TOKEN: str = os.getenv("QRCODE_ADMIN_TOKEN", "")
    
    # ── Fidealis Integration ──
    FIDEALIS_LOCAL_API_URL: str = os.getenv(
        "FIDEALIS_LOCAL_API_URL",
        "http://localhost:3001"
    )
    FIDEALIS_LOCAL_PATH: str = os.getenv(
        "FIDEALIS_LOCAL_PATH",
        "/home/name/Musique/C - API fidealis"
    )

    # ── External Projects ──
    I_EXPORT_PATH: str = os.getenv(
        "I_EXPORT_PATH",
        "/home/name/Musique/I- Export de donné vers kizeo"
    )
    
    # ── Email/Notifications ──
    SMTP_SERVER: str = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    NOTIFY_RECIPIENTS: str = os.getenv("NOTIFY_RECIPIENTS", "")
    
    # ── Logging ──
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = "%(asctime)s [%(name)s] %(levelname)s %(message)s"
    
    # ── CORS ──
    CORS_ORIGINS: list = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]
    
    class Config:
        env_file = ".env"
        extra = "allow"


# Instance globale
settings = Settings()
