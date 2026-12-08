"""Settings the Admin page can change while the app is running."""

import hashlib
import json
import re

from app.config import settings
from app.database import SessionLocal
from app.models import RuntimeSetting

USER_RE = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,31}$")
SHARE_GRACE_SECONDS = 7200


def _get(key: str) -> str | None:
    with SessionLocal() as db:
        row = db.get(RuntimeSetting, key)
        return None if row is None else row.value


def _set(values: dict[str, str]) -> None:
    with SessionLocal() as db:
        for key, value in values.items():
            row = db.get(RuntimeSetting, key)
            if row is None:
                db.add(RuntimeSetting(key=key, value=value))
            else:
                row.value = value
        db.commit()


def active_access_code() -> str:
    stored = _get("access_code")
    if stored is None:
        return settings.access_code
    return stored


def share_config() -> dict:
    enabled = _get("share_enabled")
    user = _get("share_user") or "cloud"
    password = _get("share_password") or ""
    try:
        generation = int(_get("share_generation") or "0")
    except ValueError:
        generation = 0
    return {
        "enabled": enabled == "1",
        "user": user,
        "password": password,
        "grace": SHARE_GRACE_SECONDS,
        "password_set": bool(password),
        "generation": generation,
    }


def share_token(config: dict | None = None) -> str:
    current = config or share_config()
    raw = (
        f"{int(current['enabled'])}\n{current['user']}\n{current['grace']}\n"
        f"{current.get('generation', 0)}\n{current['password']}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def save_admin(access_code: str, share_enabled: bool, share_user: str, share_password: str) -> None:
    current = share_config()
    user = (share_user or "cloud").strip()
    if not USER_RE.fullmatch(user):
        raise ValueError("Use a share sign-in made of letters and numbers, such as cloud.")
    password = share_password if share_password else current["password"]
    if "\n" in password or "\r" in password:
        raise ValueError("The share password cannot contain a line break.")
    if share_enabled and len(password) < 8:
        raise ValueError("Use a share password of at least 8 characters.")
    if share_password and len(share_password) < 8:
        raise ValueError("Use a share password of at least 8 characters.")
    _set(
        {
            "access_code": access_code,
            "share_enabled": "1" if share_enabled else "0",
            "share_user": user,
            "share_password": password,
            "share_generation": str(current["generation"] + 1),
        }
    )


def admin_view() -> dict:
    code = active_access_code()
    config = share_config()
    running = False
    if not config["enabled"]:
        detail = "The share is off."
    else:
        detail = "Turning the share on."
        path = settings.data_dir / "share-status.json"
        try:
            status = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            status = None
        if isinstance(status, dict) and status.get("token") == share_token(config):
            running = bool(status.get("running"))
            text = status.get("detail")
            if isinstance(text, str) and text:
                detail = text
    return {
        "access_code": code,
        "share_enabled": config["enabled"],
        "share_user": config["user"],
        "share_password_set": config["password_set"],
        "share_running": running,
        "share_detail": detail,
    }


def write_share_status(running: bool, detail: str) -> None:
    path = settings.data_dir / "share-status.json"
    payload = {"token": share_token(), "running": running, "detail": detail}
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(payload), encoding="utf-8")
    temporary.replace(path)
