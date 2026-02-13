#!/usr/bin/env python3
"""
Fluxo OAuth do Bling: abre o navegador para autorização, recebe o redirect
em um servidor local, troca o code por tokens e salva em JSON.

Uso (na raiz do projeto):
  python scripts/login_bling.py

Requisitos:
  - BLING_CLIENT_ID e BLING_CLIENT_SECRET no .env
  - No cadastro do app no Bling, o "Link de redirecionamento" deve ser
    exatamente o BLING_REDIRECT_URI (ex: http://localhost:8765/callback)
"""

import base64
import json
import secrets
import sys
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread
from pathlib import Path as PathLib
from urllib.parse import parse_qs, quote, urlparse

# Raiz do projeto no path
ROOT = PathLib(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx

from config.settings import get_settings
from src.auth import JsonTokenStorage, TokenData


# Estado compartilhado com o handler
_callback_event = Event()
_code_received: str | None = None
_error_received: str | None = None


class CallbackHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # reduz ruído no console

    def do_GET(self):
        global _code_received, _error_received
        parsed = urlparse(self.path)
        if parsed.path != "/callback":
            self.send_error(404)
            return
        qs = parse_qs(parsed.query)
        if "error" in qs:
            _error_received = qs["error"][0] if qs["error"] else "unknown"
            self._send_success_page(False, f"Erro: {_error_received}")
        elif "code" in qs:
            _code_received = qs["code"][0]
            self._send_success_page(True)
        else:
            self._send_success_page(False, "Parâmetro 'code' não encontrado na URL.")
        _callback_event.set()

    def _send_success_page(self, ok: bool, message: str = ""):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        if ok:
            body = (
                "<!DOCTYPE html><html><head><meta charset='utf-8'></head><body>"
                "<h1>Autorização concluída</h1><p>Você pode fechar esta janela e voltar ao terminal.</p>"
                "</body></html>"
            )
        else:
            body = (
                f"<!DOCTYPE html><html><head><meta charset='utf-8'></head><body>"
                f"<h1>Falha</h1><p>{message}</p></body></html>"
            )
        self.wfile.write(body.encode("utf-8"))


def _run_server(port: int):
    server = HTTPServer(("localhost", port), CallbackHandler)
    while not _callback_event.is_set():
        server.handle_request()
    server.server_close()


def _exchange_code_for_tokens(
    oauth_base: str,
    client_id: str,
    client_secret: str,
    redirect_uri: str,
    code: str,
) -> dict:
    """POST /Api/v3/oauth/token com grant_type=authorization_code."""
    url = f"{oauth_base.rstrip('/')}/Api/v3/oauth/token"
    basic = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    headers = {
        "Authorization": f"Basic {basic}",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    body = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
    }
    # form-urlencoded
    body_str = "&".join(f"{k}={v}" for k, v in body.items())
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(url, headers=headers, content=body_str)
    resp.raise_for_status()
    return resp.json()


def main():
    global _code_received, _error_received
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0)
    settings = get_settings()
    client_id = settings.bling_client_id
    client_secret = settings.bling_client_secret
    oauth_base = settings.bling_oauth_base
    redirect_uri = settings.bling_redirect_uri
    tokens_file = settings.bling_tokens_file

    if not client_id or not client_secret:
        print("Defina BLING_CLIENT_ID e BLING_CLIENT_SECRET no .env")
        sys.exit(1)

    # Porta a partir da redirect_uri (ex: http://localhost:8765/callback -> 8765)
    parsed = urlparse(redirect_uri)
    port = parsed.port or 8765
    path = parsed.path or "/callback"

    state = secrets.token_urlsafe(16)
    redirect_encoded = quote(redirect_uri, safe="")
    authorize_url = (
        f"{oauth_base.rstrip('/')}/Api/v3/oauth/authorize"
        f"?response_type=code&client_id={client_id}&redirect_uri={redirect_encoded}&state={state}"
    )

    print("Abrindo o navegador para você autorizar o app no Bling...")
    print("Se não abrir, acesse manualmente:")
    print(authorize_url)
    webbrowser.open(authorize_url)

    print(f"\nAguardando redirect em {redirect_uri} (porta {port})...")
    server_thread = Thread(target=_run_server, args=(port,))
    server_thread.start()
    _callback_event.wait()
    server_thread.join()

    if _error_received:
        print(f"Erro na autorização: {_error_received}")
        sys.exit(1)
    if not _code_received:
        print("Nenhum code recebido. Verifique se o redirect_uri está correto no app Bling.")
        sys.exit(1)

    print("Code recebido. Trocando por tokens...")
    try:
        data = _exchange_code_for_tokens(
            oauth_base, client_id, client_secret, redirect_uri, _code_received
        )
    except httpx.HTTPStatusError as e:
        print(f"Erro ao obter tokens: {e.response.status_code}")
        try:
            print(e.response.text)
        except Exception:
            pass
        sys.exit(1)

    access_token = data.get("access_token")
    refresh_token = data.get("refresh_token")
    if not access_token or not refresh_token:
        print("Resposta sem access_token ou refresh_token:", json.dumps(data, indent=2))
        sys.exit(1)

    expires_in = data.get("expires_in")
    expires_at = None
    if isinstance(expires_in, (int, float)) and expires_in > 0:
        expires_at = datetime.now(timezone.utc).timestamp() + expires_in
        expires_at = datetime.fromtimestamp(expires_at, tz=timezone.utc)

    tokens_path = PathLib(tokens_file) if PathLib(tokens_file).is_absolute() else ROOT / tokens_file
    storage = JsonTokenStorage(tokens_path)
    storage.save(
        TokenData(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=expires_at,
            token_type=data.get("token_type", "Bearer"),
        )
    )
    print(f"Tokens salvos em {storage._path}.")
    print("Pronto. Use o pipeline normalmente; o BlingClient pode ser ajustado para ler desse arquivo.")


if __name__ == "__main__":
    main()
