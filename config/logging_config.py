"""
Configuração de logs do pipeline: saída básica no console e detalhada em arquivo.

- Console: formato simples (data/hora, nível, mensagem).
- Arquivo: JSON Lines (uma linha JSON por evento), um arquivo por execução: pipeline_YYYY-MM-DD_HH-MM-SS.jsonl
"""

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Atributos do LogRecord que não devem ir para o JSON (internos do logging)
_RESERVED = frozenset(
    {"name", "msg", "args", "created", "filename", "funcName", "levelname", "levelno",
     "lineno", "module", "msecs", "pathname", "process", "processName", "relativeCreated",
     "stack_info", "exc_info", "exc_text", "thread", "threadName", "message", "taskName"}
)


def _serialize_value(v: Any) -> Any:
    """Converte valores para tipos serializáveis em JSON."""
    if isinstance(v, (str, int, float, bool, type(None))):
        return v
    if isinstance(v, datetime):
        return v.isoformat()
    if isinstance(v, (list, tuple)):
        return [_serialize_value(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _serialize_value(x) for k, x in v.items()}
    return str(v)


class JsonLinesFormatter(logging.Formatter):
    """Formata cada registro como uma linha JSON (JSON Lines). Timestamp em horário local."""

    def format(self, record: logging.LogRecord) -> str:
        # Horário local (ex.: Brasil UTC-3) para bater com o relógio do usuário
        ts_local = datetime.fromtimestamp(record.created).astimezone()
        out = {
            "ts": ts_local.isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for k, v in record.__dict__.items():
            if k not in _RESERVED and v is not None:
                out[k] = _serialize_value(v)
        if record.exc_info:
            out["exc"] = self.formatException(record.exc_info)
        return json.dumps(out, ensure_ascii=False)


def setup_pipeline_logging(
    log_dir: str | Path | None = None,
    base_name: str = "pipeline",
) -> logging.Logger:
    """
    Configura logging para o pipeline e retorna o logger do pipeline.
    Os handlers são anexados ao logger pai "bling_sync" para que todos os módulos
    (connectors.bling, core.landing, core.bronze, etc.) apareçam no console e no arquivo.
    - Console: nível INFO, formato simples.
    - Arquivo: nível DEBUG, JSON Lines, um arquivo por execução: base_name_YYYY-MM-DD_HH-MM-SS.jsonl
    """
    try:
        from config.settings import get_settings
        settings = get_settings()
        log_path = settings.log_path if log_dir is None else Path(log_dir)
    except Exception:
        log_path = Path(log_dir or "data/logs")

    log_path = Path(log_path)
    log_path.mkdir(parents=True, exist_ok=True)
    # Nome do arquivo em horário local (ex.: Brasil) para não ficar 3h à frente
    now = datetime.now().astimezone()
    date_time_str = now.strftime("%Y-%m-%d_%H-%M-%S")
    file_name = f"{base_name}_{date_time_str}.jsonl"
    file_path = log_path / file_name

    # Configura o logger PAI para que bling_sync.* (connectors, core, entities) todos apareçam
    root_logger = logging.getLogger("bling_sync")
    root_logger.setLevel(logging.DEBUG)
    root_logger.handlers.clear()
    root_logger.propagate = False

    # Console: formato simples, flush a cada log (evita "travar" quando rodando via subprocess)
    class _FlushingStreamHandler(logging.StreamHandler):
        def emit(self, record):
            super().emit(record)
            self.flush()
    console = _FlushingStreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    console.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-5s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    )
    root_logger.addHandler(console)

    # Arquivo: JSON Lines, detalhado
    file_handler = logging.FileHandler(file_path, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(JsonLinesFormatter())
    root_logger.addHandler(file_handler)

    root_logger.debug("logging_configurado", extra={"log_file": str(file_path)})
    return logging.getLogger("bling_sync.pipeline")


def get_logger(name: str = "bling_sync.pipeline") -> logging.Logger:
    """Retorna um logger (usa o já configurado ou um filho)."""
    return logging.getLogger(name)
