# Cria o work pool (se nao existir) e faz deploy de todos os flows no Prefect UI.
# Uso: .\scripts\deploy_prefect_flows.ps1
# Opcional: uma vez no PC, rode: prefect config set PREFECT_API_URL="http://127.0.0.1:4200/api"

$ErrorActionPreference = "Stop"
if (-not $env:PREFECT_API_URL) { $env:PREFECT_API_URL = "http://127.0.0.1:4200/api" }
$pool = "default-agent-pool"

Write-Host "Criando work pool '$pool' (tipo process) se nao existir..."
prefect work-pool create $pool --type process 2>$null
if ($LASTEXITCODE -ne 0) {
    # Pode ja existir
    prefect work-pool ls | Out-Null
}

Write-Host "Deploy dos flows..."
$deploys = @(
    @{ path = "flows/landing_flow.py:landing_flow"; name = "bling-landing" },
    @{ path = "flows/bronze_flow.py:bronze_flow"; name = "bling-bronze" },
    @{ path = "flows/silver_flow.py:silver_flow"; name = "bling-silver" },
    @{ path = "flows/gold_flow.py:gold_flow"; name = "bling-gold" },
    @{ path = "flows/pipeline_flow.py:bling_sync_flow"; name = "bling-sync-pipeline" }
)
foreach ($d in $deploys) {
    Write-Host "  $($d.name)..."
    # Duas respostas "n": (1) codigo local, nao pull remoto (2) nao configurar schedules agora
    "n`nn" | prefect deploy $d.path --name $d.name --pool $pool
}
Write-Host "Concluido. Abra a UI e inicie um worker: prefect worker start --pool $pool"
