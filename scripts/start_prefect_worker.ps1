# Inicia o worker Prefect com UTF-8 para evitar UnicodeDecodeError ao capturar logs.
# Uso: .\scripts\start_prefect_worker.ps1
# Opcional: uma vez no PC, rode: prefect config set PREFECT_API_URL="http://127.0.0.1:4200/api"

if (-not $env:PREFECT_API_URL) { $env:PREFECT_API_URL = "http://127.0.0.1:4200/api" }
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
prefect worker start --pool default-agent-pool
