"""Implementação de TokenStorage que persiste em arquivo JSON."""

import json
from pathlib import Path
from typing import Optional

from src.auth.token_storage import TokenData, TokenStorage


def _serialize_dt(dt) -> Optional[str]:
    return dt.isoformat() if dt else None


def _deserialize_dt(s: Optional[str]):
    if not s:
        return None
    from datetime import datetime
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


class JsonTokenStorage(TokenStorage):
    """Guarda tokens em um arquivo JSON. Caminho configurável."""

    def __init__(self, file_path: str | Path):
        self._path = Path(file_path)

    def get(self) -> Optional[TokenData]:
        if not self._path.exists():
            return None
        try:
            raw = self._path.read_text(encoding="utf-8")
            data = json.loads(raw)
            expires_at = _deserialize_dt(data.get("expires_at"))
            return TokenData(
                access_token=data["access_token"],
                refresh_token=data["refresh_token"],
                expires_at=expires_at,
                token_type=data.get("token_type", "Bearer"),
            )
        except (json.JSONDecodeError, KeyError):
            return None

    def save(self, data: TokenData) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "access_token": data.access_token,
            "refresh_token": data.refresh_token,
            "expires_at": _serialize_dt(data.expires_at),
            "token_type": data.token_type,
        }
        self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def clear(self) -> None:
        if self._path.exists():
            self._path.unlink()
