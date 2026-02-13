"""Bronze: lê landing e insere em sbling_bronze_* (um entidade por vez)."""

import json
from pathlib import Path

import sys
from pathlib import Path as P
_root = P(__file__).resolve().parents[2]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from config.settings import get_settings
from src.connectors.mysql import connection_ctx
from src.sync.pointer import get_bronze_pointer

try:
    from config.logging_config import get_logger
    _log = get_logger("bling_sync.core.bronze")
except ImportError:
    _log = None


def _list_landing_files(landing_base: Path, entity_name: str) -> list[Path]:
    entity_dir = landing_base / entity_name
    if not entity_dir.exists():
        return []
    files = []
    for date_dir in entity_dir.iterdir():
        if date_dir.is_dir():
            for f in date_dir.glob("*.json"):
                files.append(f)
    return sorted(files)


def _landing_path_relative_to_base(fpath: Path, landing_base: Path) -> str:
    """Caminho relativo ao landing_base para comparação/ponteiro (ex: produtos/2026-02-13/abc_page_1.json)."""
    try:
        return fpath.relative_to(landing_base).as_posix()
    except ValueError:
        return str(fpath)


def run_bronze_one(
    entity_name: str,
    table_bronze: str,
    endpoint_path: str,
    landing_base: Path | None = None,
    force_full: bool = False,
) -> int:
    """
    Lê os JSON da landing da entidade e insere em table_bronze.
    Processa apenas arquivos novos (path > last_landing_path no sbling_bronze_pointer).
    Use force_full=True para reprocessar todos os arquivos (ignora ponteiro).
    Retorna número de linhas inseridas.
    """
    if landing_base is None:
        landing_base = get_settings().landing_path
    files = _list_landing_files(landing_base, entity_name)
    last_path = None if force_full else get_bronze_pointer(entity_name)
    if last_path is not None:
        to_process = [
            f for f in files
            if _landing_path_relative_to_base(f, landing_base) > last_path
        ]
    else:
        to_process = files
    if _log:
        _log.info(
            "Bronze: tabela=%s, entidade=%s, arquivos_landing_total=%s, arquivos_novos=%s",
            table_bronze, entity_name, len(files), len(to_process),
            extra={"tabela": table_bronze, "entidade": entity_name, "total": len(files), "novos": len(to_process)},
        )
    if len(to_process) == 0 and _log:
        if len(files) == 0:
            _log.warning("Bronze: nenhum arquivo em %s. Execute o estágio Landing antes.", landing_base / entity_name)
        else:
            _log.info("Bronze: nenhum arquivo novo para processar (já processados %s).", len(files))
    inserted = 0
    parse_errors = 0
    with connection_ctx() as conn:
        with conn.cursor() as cur:
            for idx, fpath in enumerate(to_process, 1):
                try:
                    raw = fpath.read_text(encoding="utf-8")
                    data = json.loads(raw)
                except (json.JSONDecodeError, OSError) as e:
                    parse_errors += 1
                    if _log:
                        _log.warning(
                            "Bronze: arquivo com erro de leitura/parse",
                            extra={"arquivo": fpath.name, "erro": str(e), "entidade": entity_name},
                        )
                    continue
                registros = len(data.get("data")) if isinstance(data.get("data"), list) else 0
                payload = json.dumps(data, ensure_ascii=False)
                batch_id = fpath.stem.split("_page_")[0] if "_page_" in fpath.stem else fpath.stem
                cur.execute(
                    f"INSERT INTO {table_bronze} (payload, batch_id, source_file, endpoint) VALUES (%s, %s, %s, %s)",
                    (payload, batch_id, str(fpath.name), endpoint_path),
                )
                rowcount = cur.rowcount
                inserted += rowcount
                rel_path = _landing_path_relative_to_base(fpath, landing_base)
                cur.execute(
                    """
                    INSERT INTO sbling_bronze_pointer (entity_name, last_landing_path)
                    VALUES (%s, %s)
                    ON DUPLICATE KEY UPDATE last_landing_path = VALUES(last_landing_path), updated_at = CURRENT_TIMESTAMP
                    """,
                    (entity_name, rel_path),
                )
                if _log:
                    _log.debug(
                        "Bronze: arquivo=%s registros_payload=%s inserido=%s",
                        fpath.name,
                        registros,
                        rowcount,
                        extra={"arquivo": fpath.name, "registros_payload": registros, "inserido": rowcount, "entidade": entity_name},
                    )
                if _log and idx % 50 == 0:
                    _log.info("  %s: progresso %s/%s arquivos, %s linha(s) inserida(s)", table_bronze, idx, len(to_process), inserted)
    if _log:
        _log.info(
            "Bronze concluído: tabela=%s, total_linhas=%s, erros_parse=%s",
            table_bronze,
            inserted,
            parse_errors,
            extra={"tabela": table_bronze, "total_linhas": inserted, "erros_parse": parse_errors},
        )
    return inserted
