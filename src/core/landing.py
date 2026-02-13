"""Landing: um endpoint/entidade por vez (core)."""

import json
from datetime import datetime, timedelta
from pathlib import Path

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from config.settings import get_settings
from src.connectors.bling import BlingClient
from src.ingestion.endpoints import EndpointConfig
from src.sync.pointer import get_pointer, update_pointer

try:
    from config.logging_config import get_logger
    _log = get_logger("bling_sync.core.landing")
except ImportError:
    _log = None

MAX_ALTERACAO_INTERVAL_DAYS = 365


def _format_datetime_alteracao(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _extra_params_incremental(cfg: EndpointConfig, ptr: dict) -> dict | None:
    """Parâmetros de data para a API (dataAlteracaoInicial/Final) em horário local."""
    last_run = ptr.get("last_run_at")
    if not last_run:
        return None
    if isinstance(last_run, str):
        try:
            last_run = datetime.fromisoformat(last_run.replace("Z", "+00:00"))
        except Exception:
            return None
    # Tudo em horário local: ponteiro e API esperam local
    if last_run.tzinfo is not None:
        last_run = last_run.astimezone().replace(tzinfo=None)
    now = datetime.now()
    final = last_run + timedelta(days=MAX_ALTERACAO_INTERVAL_DAYS) if (now - last_run).days > MAX_ALTERACAO_INTERVAL_DAYS else now
    base = dict(cfg.extra_params) if cfg.extra_params else {}
    base[cfg.date_filter_initial_param] = _format_datetime_alteracao(last_run)
    base[cfg.date_filter_final_param] = _format_datetime_alteracao(final)
    return base


def run_landing_one(cfg: EndpointConfig, force_full: bool = False) -> tuple[int, str, str]:
    """
    Executa landing para uma única entidade (EndpointConfig).
    Retorna (número de arquivos gravados, date_str, ts_prefix) para uso pela task de detalhe (ex.: produto).
    """
    settings = get_settings()
    landing_base = settings.landing_path
    client = BlingClient()
    date_str = datetime.now().astimezone().strftime("%Y-%m-%d")

    ptr = None if force_full else get_pointer(cfg.entity_name)
    start_page = 1
    extra_params = dict(cfg.extra_params) if cfg.extra_params else {}

    if not force_full and ptr:
        date_params = _extra_params_incremental(cfg, ptr)
        if date_params:
            extra_params = date_params
            start_page = 1
            if _log:
                desde = extra_params.get(cfg.date_filter_initial_param)
                _log.info("Landing: entidade=%s, incremental por data (desde %s)", cfg.entity_name, desde)
        else:
            start_page = (ptr.get("last_page") or 0) + 1

    if _log and not extra_params.get(cfg.date_filter_initial_param):
        _log.info("Landing: entidade=%s, endpoint=%s, página_inicial=%s", cfg.entity_name, cfg.path, start_page)

    entity_dir = landing_base / cfg.entity_name / date_str
    entity_dir.mkdir(parents=True, exist_ok=True)
    # Prefixo do arquivo: data/hora primeiro (ordenação), depois entidade e página
    ts_prefix = datetime.now().astimezone().strftime("%Y-%m-%d_%H-%M-%S")
    file_count = 0
    last_page = start_page
    status = "ok"
    message = None
    try:
        for page, data in client.iterate_pages(
            cfg.path,
            limit=cfg.limit,
            start_page=start_page,
            extra_params=extra_params or None,
        ):
            registros = len(data.get("data")) if isinstance(data.get("data"), list) else 0
            fpath = entity_dir / f"{ts_prefix}_{cfg.entity_name}_page_{page}.json"
            fpath.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
            file_count += 1
            last_page = page
            if _log:
                _log.info(
                    "Landing: entidade=%s página=%s registros=%s arquivo=%s",
                    cfg.entity_name,
                    page,
                    registros,
                    fpath.name,
                    extra={"entity": cfg.entity_name, "page": page, "registros": registros, "arquivo": fpath.name},
                )
            if file_count % 50 == 0 and _log:
                _log.info("  %s: progresso %s arquivo(s)", cfg.entity_name, file_count)
        if _log:
            _log.info(
                "Landing concluído: entidade=%s, arquivos=%s, última_página=%s",
                cfg.entity_name,
                file_count,
                last_page,
                extra={"entity": cfg.entity_name, "total_arquivos": file_count, "ultima_pagina": last_page},
            )
        update_pointer(cfg.entity_name, cfg.path, last_page=last_page, status=status, message=message)
    except Exception as e:
        status = "error"
        message = str(e)
        update_pointer(cfg.entity_name, cfg.path, last_page=last_page, status=status, message=message)
        raise
    return (file_count, date_str, ts_prefix)


def run_landing_entity_detalhe_unico(
    listagem_path: str,
    listagem_limit: int,
    entity_name: str,
    get_detail_fn,
    landing_base: Path,
    delay_seconds: float = 0.5,
) -> tuple[int, str, str]:
    """
    Faz listagem em memória (GET paginado), extrai IDs, busca detalhe de cada um
    e grava um único arquivo com array: landing/<entity_name>/<date>/<ts>_<entity_name>.json.
    Bronze lê só esse arquivo (nome da entidade final: produto ou contato).
    Retorna (quantidade de itens no array, date_str, ts_prefix).
    """
    import time
    date_str = datetime.now().astimezone().strftime("%Y-%m-%d")
    ts_prefix = datetime.now().astimezone().strftime("%Y-%m-%d_%H-%M-%S")
    client = BlingClient()
    ids: list[int] = []
    for _page, data in client.iterate_pages(listagem_path, limit=listagem_limit):
        for item in (data.get("data") or []):
            if isinstance(item, dict) and item.get("id") is not None:
                ids.append(int(item["id"]))
    ids = sorted(set(ids))
    if not ids:
        if _log:
            _log.warning("Landing %s: nenhum id na listagem", entity_name)
        out_dir = landing_base / entity_name / date_str
        out_dir.mkdir(parents=True, exist_ok=True)
        fpath = out_dir / f"{ts_prefix}_{entity_name}.json"
        fpath.write_text("[]", encoding="utf-8")
        return (0, date_str, ts_prefix)
    items: list[dict] = []
    for i, id_bling in enumerate(ids, 1):
        try:
            data = get_detail_fn(id_bling)
            payload = data.get("data", data) if isinstance(data, dict) else data
            if isinstance(payload, dict):
                items.append(payload)
            if _log and i % 100 == 0:
                _log.info("Landing %s: %s/%s detalhes", entity_name, i, len(ids))
        except Exception as e:
            if _log:
                _log.warning("Landing %s: falha GET %s/%s: %s", entity_name, entity_name, id_bling, e)
        if delay_seconds > 0:
            time.sleep(delay_seconds)
    out_dir = landing_base / entity_name / date_str
    out_dir.mkdir(parents=True, exist_ok=True)
    fpath = out_dir / f"{ts_prefix}_{entity_name}.json"
    fpath.write_text(json.dumps(items, ensure_ascii=False, indent=0), encoding="utf-8")
    if _log:
        _log.info("Landing %s concluído: 1 arquivo com %s itens em %s", entity_name, len(items), fpath)
    return (len(items), date_str, ts_prefix)


def run_landing_produto(landing_base: Path, delay_seconds: float = 0.5) -> tuple[int, str, str]:
    """
    Listagem em memória (GET /produtos) + detalhe (GET /produtos/{id}) para cada ID.
    Grava um único arquivo: produto/<date>/<ts>_produto.json (array).
    Retorna (quantidade de itens, date_str, ts_prefix).
    """
    client = BlingClient()
    return run_landing_entity_detalhe_unico(
        "/Api/v3/produtos",
        100,
        "produto",
        client.get_produto,
        landing_base,
        delay_seconds=delay_seconds,
    )


def run_landing_contato(landing_base: Path, delay_seconds: float = 0.5) -> tuple[int, str, str]:
    """
    Listagem em memória (GET /contatos) + detalhe (GET /contatos/{id}) para cada ID.
    Grava um único arquivo: contato/<date>/<ts>_contato.json (array).
    Retorna (quantidade de itens, date_str, ts_prefix).
    """
    client = BlingClient()
    return run_landing_entity_detalhe_unico(
        "/Api/v3/contatos",
        100,
        "contato",
        client.get_contato,
        landing_base,
        delay_seconds=delay_seconds,
    )
