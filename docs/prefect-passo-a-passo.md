# Prefect: passo a passo

Ordem para subir o servidor (Docker), fazer deploy dos flows e rodar o worker. Servidor e CLI usam **Prefect 3**.

---

## Passo 1: Subir o servidor Prefect (Docker)

Um **único container**, SQLite embutido (sem Postgres nem Redis). Na pasta do projeto:

```powershell
cd D:\projetos\bling_sync
docker compose -f docker/prefect.yml up -d
```

A UI fica em **http://localhost:4200**. Logs: `docker compose -f docker/prefect.yml logs -f`

---

## Passo 2: Apontar o CLI para o servidor (uma vez)

**Opção A** — Persistir no Prefect (recomendado): rode **uma vez** no PC e esqueça:

```powershell
prefect config set PREFECT_API_URL="http://127.0.0.1:4200/api"
```

**Opção B** — Não fazer nada: os scripts de deploy e worker já setam essa URL automaticamente se não estiver definida. Só rode os scripts a partir da pasta do projeto.

---

## Passo 3: Deploy dos flows (uma vez)

Ainda na pasta do projeto, com `PREFECT_API_URL` já definido:

```powershell
.\scripts\deploy_prefect_flows.ps1
```

Isso cria o work pool (se não existir) e registra os 5 deployments na UI (bling-landing, bling-bronze, bling-silver, bling-gold, bling-sync-pipeline).

---

## Passo 4: Iniciar o worker

Abra **um terminal**, na pasta do projeto, e deixe rodando:

```powershell
cd D:\projetos\bling_sync
.\scripts\start_prefect_worker.ps1
```

Não feche esse terminal: o worker precisa ficar ativo para executar os flows quando você clicar em "Run" na UI.

---

## Passo 5: Usar a UI

1. Abra **http://localhost:4200**
2. Vá em **Deployments**
3. Clique em um (ex.: bling-landing) → **Run** para executar agora, ou **Schedule** para agendar

Os runs aparecem em **Flow Runs** e são executados pelo worker do passo 4.

---

## Resumo rápido

| Passo | O quê | Comando / ação |
|-------|--------|-----------------|
| 1 | Servidor no ar | `docker compose -f docker/prefect.yml up -d` |
| 2 | API no CLI (uma vez) | `prefect config set PREFECT_API_URL="http://127.0.0.1:4200/api"` ou deixar os scripts setarem |
| 3 | Registrar flows (uma vez) | `.\scripts\deploy_prefect_flows.ps1` |
| 4 | Worker rodando | `.\scripts\start_prefect_worker.ps1` (deixar terminal aberto) |
| 5 | Rodar/agendar | Abrir http://localhost:4200 → Deployments → Run |

---

## Parar tudo

- Worker: `Ctrl+C` no terminal do worker.
- Servidor: `docker compose -f docker/prefect.yml down`

---

**Postgres + Redis** só entram na jogada se você for escalar (vários workers de API, múltiplas instâncias do servidor). Para rodar na sua máquina e ver a UI, um container com SQLite resolve.
