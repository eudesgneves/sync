"""Cliente HTTP para a API Bling (OAuth, paginação, rate limit)."""

import json
import time
from urllib.parse import urlencode
from typing import Any

import httpx

# Permite importar config quando o projeto é executado a partir da raiz
import sys
from pathlib import Path
_root = Path(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

try:
    from config.settings import get_settings
except ImportError:
    get_settings = None
try:
    from src.auth import JsonTokenStorage
except ImportError:
    JsonTokenStorage = None

try:
    from config.logging_config import get_logger
    _log_bling = get_logger("bling_sync.connectors.bling")
except ImportError:
    _log_bling = None


class BlingAPIError(Exception):
    """Erro na resposta da API Bling."""

    def __init__(self, message: str, status_code: int | None = None, body: Any = None):
        self.status_code = status_code
        self.body = body
        super().__init__(message)


class BlingClient:
    """Cliente para a API REST Bling v3 (OAuth 2.0, GET paginado)."""

    def __init__(
        self,
        base_url: str | None = None,
        access_token: str | None = None,
        timeout: float = 30.0,
        max_retries: int = 3,
        retry_backoff: float = 2.0,
    ):
        settings = get_settings() if get_settings else None
        self.base_url = (base_url or (settings.bling_base_url if settings else "")).rstrip("/")
        self.access_token = access_token or (settings.bling_access_token if settings else "")
        # Se ainda vazio, tenta ler do arquivo de tokens (ex: após login_bling)
        if not self.access_token and get_settings and JsonTokenStorage:
            s = get_settings()
            if s.bling_tokens_file:
                from pathlib import Path
                p = Path(s.bling_tokens_file)
                if not p.is_absolute():
                    p = _root / p
                store = JsonTokenStorage(p)
                tok = store.get()
                if tok:
                    self.access_token = tok.access_token
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_backoff = retry_backoff

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_data: dict | None = None,
    ) -> dict[str, Any]:
        base_url = f"{self.base_url}{path}" if path.startswith("/") else f"{self.base_url}/{path}"
        full_url = base_url
        if params:
            full_url = f"{base_url}?{urlencode(params)}"
        last_exc = None
        for attempt in range(self.max_retries):
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.request(
                        method,
                        base_url,
                        params=params,
                        json=json_data,
                        headers=self._headers(),
                    )
                status_code = resp.status_code
                if status_code == 429:
                    if _log_bling:
                        _log_bling.warning("API Bling rate limit (429), tentativa %s", attempt + 1, extra={"url": full_url})
                    wait = self.retry_backoff ** (attempt + 1)
                    time.sleep(wait)
                    continue
                if status_code >= 400:
                    try:
                        body = resp.json()
                    except Exception:
                        body = resp.text
                    if _log_bling:
                        _log_bling.error(
                            "API Bling erro HTTP",
                            extra={"url": full_url, "method": method, "status_code": status_code, "body_preview": str(body)[:500]},
                        )
                    raise BlingAPIError(
                        f"API Bling error: {status_code}",
                        status_code=status_code,
                        body=body,
                    )
                body = resp.json()
                # Log sucesso: URL, status, se retornou dados e quantidade (para listas)
                data = body.get("data") if isinstance(body, dict) else None
                data_count = len(data) if isinstance(data, list) else (1 if data else 0)
                retornou_dados = data_count > 0
                if _log_bling:
                    _log_bling.info(
                        "API Bling request OK",
                        extra={
                            "url": full_url,
                            "method": method,
                            "status_code": status_code,
                            "retornou_dados": retornou_dados,
                            "data_count": data_count,
                        },
                    )
                return body
            except BlingAPIError:
                raise
            except httpx.HTTPError as e:
                last_exc = e
                if _log_bling:
                    _log_bling.warning("Request HTTP error", extra={"url": full_url, "attempt": attempt + 1, "error": str(e)})
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_backoff ** (attempt + 1))
        if _log_bling:
            _log_bling.error("Request falhou após retries", extra={"url": full_url, "error": str(last_exc)})
        raise BlingAPIError(f"Request failed after {self.max_retries} retries: {last_exc}")

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """GET em um endpoint. path deve começar com / (ex: /Api/v3/produtos)."""
        return self._request("GET", path, params=params)

    def get_produto(self, id_produto: int | str) -> dict[str, Any]:
        """
        GET /Api/v3/produtos/{id} — retorna o produto completo (estrutura, marca, categoria, etc.).
        A listagem GET /produtos retorna só resumo (nome, codigo, preco, tipo, situacao); use este
        método para obter todos os campos.
        """
        path = f"/Api/v3/produtos/{id_produto}"
        return self.get(path)

    def get_contato(self, id_contato: int | str) -> dict[str, Any]:
        """
        GET /Api/v3/contatos/{id} — retorna o contato completo.
        A listagem GET /contatos retorna só resumo; use este método para obter todos os campos.
        """
        path = f"/Api/v3/contatos/{id_contato}"
        return self.get(path)

    def get_paginated(
        self,
        path: str,
        page: int = 1,
        limit: int = 100,
        extra_params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """GET com paginação (pagina, limite). Retorna o JSON da resposta."""
        params = {"pagina": page, "limite": limit}
        if extra_params:
            params.update(extra_params)
        return self.get(path, params=params)

    def iterate_pages(
        self,
        path: str,
        limit: int = 100,
        start_page: int = 1,
        extra_params: dict[str, Any] | None = None,
    ):
        """Gera (page_number, response_dict) para cada página até não haver mais dados."""
        page = start_page
        while True:
            data = self.get_paginated(path, page=page, limit=limit, extra_params=extra_params)
            yield page, data
            # API Bling retorna { "data": [ ... ] } ou similar
            items = data.get("data") if isinstance(data.get("data"), list) else []
            if not items or len(items) < limit:
                break
            page += 1
