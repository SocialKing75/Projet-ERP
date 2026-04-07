"""
Persistance JSON de l'état Phase A → B.
Chaque item Monday en attente a un fichier {item_id}.waiting.json.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from backend.common import get_logger

logger = get_logger("chef.services.state")


def _state_dir() -> Path:
    appdata = os.environ.get("APPDATA", "")
    if appdata:
        d = Path(appdata) / "GrandChef" / "workflow_state"
    else:
        d = Path(__file__).parent.parent.parent / "workflow_state"
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_waiting(item_id: str, data: dict) -> None:
    """Sauvegarde l'état Phase A (en attente du webhook Kizeo)."""
    path = _state_dir() / f"{item_id}.waiting.json"
    payload = {
        "item_id": item_id,
        "saved_at": datetime.now().isoformat(),
        **data,
    }
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
    logger.info("State waiting sauve: %s", item_id)


def load_waiting(item_id: str) -> Optional[dict]:
    """Charge l'état d'un item Monday par son ID."""
    path = _state_dir() / f"{item_id}.waiting.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def find_waiting_by_ref(kizeo_ref: str) -> Optional[dict]:
    """Trouve un état en attente par la valeur du champ de référence Kizeo."""
    for path in _state_dir().glob("*.waiting.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if str(data.get("kizeo_ref", "")) == str(kizeo_ref):
                return data
        except Exception:
            continue
    return None


def find_any_waiting() -> Optional[dict]:
    """Fallback : retourne le plus ancien état en attente."""
    candidates = list(_state_dir().glob("*.waiting.json"))
    if not candidates:
        return None
    candidates.sort(key=lambda p: p.stat().st_mtime)
    try:
        return json.loads(candidates[0].read_text(encoding="utf-8"))
    except Exception:
        return None


def delete_waiting(item_id: str) -> None:
    path = _state_dir() / f"{item_id}.waiting.json"
    if path.exists():
        path.unlink()
        logger.info("State supprime: %s", item_id)


def list_waiting() -> list[dict]:
    """Liste tous les états en attente (pour debug/dashboard)."""
    result = []
    for path in sorted(_state_dir().glob("*.waiting.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            result.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return result
