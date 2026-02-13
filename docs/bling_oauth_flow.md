# Fluxo de tokens OAuth 2.0 – Bling API

Conforme a documentação em [developer.bling.com.br – Aplicativos / Códigos de acesso](https://developer.bling.com.br/aplicativos).

O Bling utiliza **apenas** o fluxo **Authorization Code**. O `authorization_code` expira em **1 minuto**. O `refresh_token` tem validade de **30 dias**.

---

## Diagrama do fluxo

```mermaid
sequenceDiagram
  participant User as Usuário
  participant App as Client App
  participant Browser as Navegador
  participant BlingAuth as Bling Authorization
  participant BlingToken as Bling /token

  Note over App: 1. Obter authorization_code
  App->>User: Redireciona para URL de autorização
  User->>Browser: Acessa URL
  Browser->>BlingAuth: GET /Api/v3/oauth/authorize?response_type=code&client_id=...&redirect_uri=...
  BlingAuth->>User: Login e autorização
  User->>BlingAuth: Autoriza
  BlingAuth->>Browser: Redirect redirect_uri?code=CODE&state=...
  Browser->>App: Callback com code (servidor local)

  Note over App: 2. Trocar code por tokens
  App->>BlingToken: POST /Api/v3/oauth/token (Basic client_id:secret)
  Note right of App: Body: grant_type=authorization_code, code=CODE
  BlingToken->>App: 200 { access_token, refresh_token, expires_in }
  App->>App: TokenStorage.save(tokens)

  Note over App: 3. Uso
  App->>BlingToken: GET /Api/v3/... (Bearer access_token)
  BlingToken->>App: 200 dados

  Note over App: 4. Refresh (access expirado)
  App->>BlingToken: POST /Api/v3/oauth/token (Basic), body: grant_type=refresh_token
  BlingToken->>App: 200 { access_token, refresh_token, ... }
  App->>App: TokenStorage.save(tokens)
```

---

## Passos

1. **Autorização:** Abrir no navegador a URL `GET /Api/v3/oauth/authorize?response_type=code&client_id=...&redirect_uri=...&state=...` (base: `https://www.bling.com.br`). O usuário autoriza; o Bling redireciona para `redirect_uri?code=CODE` (o `code` vale 1 minuto).
2. **Trocar code por tokens:** `POST /Api/v3/oauth/token` com header **Basic** (client_id:client_secret em Base64), body `grant_type=authorization_code&code=CODE&redirect_uri=...`. Resposta: `access_token`, `refresh_token`, `expires_in`.
3. **Uso:** Chamadas à API v3 com `Authorization: Bearer {access_token}`.
4. **Refresh:** `POST /Api/v3/oauth/token` com `grant_type=refresh_token&refresh_token=...` (mesmo Basic). Persistir novos tokens.
5. **Revogar (opcional):** `POST /Api/v3/oauth/revoke` (ou conforme doc Bling) com token no body.

Use o script `scripts/login_bling.py` para realizar o fluxo 1 e 2 e gravar os tokens em JSON.
