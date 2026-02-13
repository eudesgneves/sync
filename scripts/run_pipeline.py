#!/usr/bin/env python3
"""
CLI para executar estágios do pipeline Bling por entidade (landing | bronze | silver | gold | enrich | all).
Cada estágio itera sobre as entidades registradas em src/entities/; a lógica é por entidade.
Uso: python scripts/run_pipeline.py --stage all
      python scripts/run_pipeline.py --stage landing --entity produto
      python scripts/run_pipeline.py --stage landing --entity contato
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import typer
from typing import Optional

from config.logging_config import setup_pipeline_logging

app = typer.Typer(help="Pipeline Bling por entidade: landing -> bronze -> silver -> [enrich] -> gold")


@app.callback(invoke_without_command=True)
def main(
    stage: str = typer.Option("all", "--stage", "-s", help="landing | bronze | silver | gold | enrich | all"),
    entity: Optional[str] = typer.Option(None, "--entity", "-e", help="Só processar esta entidade"),
    force_full: bool = typer.Option(False, "--full", help="Landing: ignorar ponteiro (sync completo)"),
    enrich_delay: float = typer.Option(0.5, "--enrich-delay", help="Segundos entre requests no enrich (rate limit)"),
) -> None:
    if stage not in ("landing", "bronze", "silver", "gold", "enrich", "all"):
        typer.echo(f"Stage inválido: {stage}. Use landing, bronze, silver, gold, enrich ou all.", err=True)
        raise typer.Exit(1)

    logger = setup_pipeline_logging()
    logger.info("Pipeline iniciado", extra={"stage": stage, "entity": entity, "force_full": force_full})

    from src.entities import get_entities
    from src.ingestion.landing import run_landing
    from src.core.bronze import run_bronze_one
    from src.core.silver import run_silver_one
    from config.settings import get_settings

    entities = get_entities(entity)
    if not entities:
        typer.echo(f"Nenhuma entidade encontrada para entity={entity}", err=True)
        raise typer.Exit(1)

    if stage == "landing" or stage == "all":
        t0 = time.perf_counter()
        logger.info("Executando Landing (por entidade)...")
        for name, n in run_landing(entity_name=entity, force_full=force_full):
            logger.info("  %s: %s arquivo(s)/itens", name, n)
        logger.info("Landing concluído", extra={"duration_ms": round((time.perf_counter() - t0) * 1000)})

    if stage == "bronze" or stage == "all":
        t0 = time.perf_counter()
        logger.info("Executando Bronze (por entidade)...")
        landing_base = get_settings().landing_path
        for spec in entities:
            n = run_bronze_one(
                spec["entity_name"],
                spec["bronze_table"],
                spec["endpoint_config"].path,
                landing_base=landing_base,
            )
            logger.info("  %s: %s linha(s)", spec["entity_name"], n)
        logger.info("Bronze concluído", extra={"duration_ms": round((time.perf_counter() - t0) * 1000)})

    if stage == "silver" or stage == "all":
        t0 = time.perf_counter()
        logger.info("Executando Silver (por entidade)...")
        for spec in entities:
            n = run_silver_one(
                spec["entity_name"],
                spec["bronze_table"],
                spec["silver_table"],
                spec["extract_row"],
                spec["silver_upsert_sql"],
            )
            logger.info("  %s: %s linha(s) afetada(s)", spec["entity_name"], n)
        logger.info("Silver concluído", extra={"duration_ms": round((time.perf_counter() - t0) * 1000)})

    if stage == "enrich" or (stage == "all" and any(s.get("run_enrich") for s in entities)):
        for spec in entities:
            run_enrich = spec.get("run_enrich")
            if not run_enrich:
                continue
            t0 = time.perf_counter()
            logger.info("Executando Enrich: %s...", spec["entity_name"])
            n = run_enrich(delay_seconds=enrich_delay)
            logger.info("  %s: %s registro(s) detalhe", spec["entity_name"], n)
            logger.info("Enrich %s concluído", spec["entity_name"], extra={"duration_ms": round((time.perf_counter() - t0) * 1000)})

    if stage == "gold" or stage == "all":
        from src.stages.gold import run_gold
        t0 = time.perf_counter()
        logger.info("Executando Gold...")
        result = run_gold()
        dur = round((time.perf_counter() - t0) * 1000)
        for tbl, n in result:
            logger.info("  %s: %s linha(s)", tbl, n)
        logger.info("Gold concluído", extra={"stage": "gold", "results": result, "duration_ms": dur})

    logger.info("Pipeline concluído.")


if __name__ == "__main__":
    app()
