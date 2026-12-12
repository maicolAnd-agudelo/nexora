"""Clave para firmar los tokens: la del .env, o una generada y guardada en DATA."""

import os
import secrets
from functools import lru_cache
from pathlib import Path

from nexora.core.config import Settings

SECRET_FILE = Path(".secrets") / "jwt.key"


def jwt_secret(settings: Settings) -> str:
    if settings.jwt_secret_key is not None:
        return settings.jwt_secret_key.get_secret_value()
    return _stored_secret(str(settings.data_dir / SECRET_FILE))


@lru_cache
def _stored_secret(path: str) -> str:
    """Lee la clave guardada o crea una nueva, legible solo por el usuario del proceso."""
    file = Path(path)
    if file.exists():
        return file.read_text(encoding="utf-8").strip()

    file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    value = secrets.token_hex(32)
    try:
        # O_EXCL: si dos procesos arrancan a la vez, solo uno crea el archivo.
        fd = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return file.read_text(encoding="utf-8").strip()
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(value)
    return value
