"""Interface de armazenamento de tokens OAuth (Bling)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class TokenData:
    """Dados dos tokens a persistir."""

    access_token: str
    refresh_token: str
    expires_at: Optional[datetime] = None  # UTC; None se desconhecido
    token_type: str = "Bearer"

    def is_expired(self, margin_seconds: int = 60) -> bool:
        """True se access_token está expirado (ou dentro de margin_seconds)."""
        if self.expires_at is None:
            return False
        exp = self.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        return (exp.timestamp() - margin_seconds) <= now.timestamp()


class TokenStorage(ABC):
    """Interface para quem implementar o armazenamento de tokens."""

    @abstractmethod
    def get(self) -> Optional[TokenData]:
        """Retorna os tokens armazenados ou None se não houver."""
        ...

    @abstractmethod
    def save(self, data: TokenData) -> None:
        """Persiste os tokens (sobrescreve)."""
        ...

    @abstractmethod
    def clear(self) -> None:
        """Remove os tokens armazenados."""
        ...
