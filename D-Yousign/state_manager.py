import json
import logging
import os
import tempfile

logger = logging.getLogger(__name__)

STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")


def load() -> dict:
    if not os.path.exists(STATE_FILE):
        return {}
    with open(STATE_FILE, "r") as f:
        return json.load(f)


def save(state: dict) -> None:
    dir_name = os.path.dirname(STATE_FILE)
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, STATE_FILE)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def set_entry(state: dict, filename: str, **kwargs) -> None:
    if filename not in state:
        state[filename] = {}
    state[filename].update(kwargs)
    save(state)
    logger.debug("État mis à jour pour %s : %s", filename, state[filename])


def get_entry(state: dict, filename: str) -> dict | None:
    return state.get(filename)
