#!/usr/bin/env python3
"""
Menu de setup do projeto Bling Sync (menus em blocos, interativo).

Uso (na raiz do projeto):
  python scripts/setup.py

Primeiro nível: Bling | Database | Pipeline | Sair
- Bling: Login, Ver credenciais
- Database: Executar scripts, Ver tabelas (sbling_*), Testar conexão
- Pipeline: Completo (todas entidades) ou por estágio e entidade (ex: só Bronze de produtos)

Requer: questionary (menu com setas), tabulate (visualizar registros).
"""

import os
import subprocess
import sys
from pathlib import Path

# Raiz do projeto no path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SCRIPT_DIR = ROOT / "scripts"
MIGRATIONS_DIR = ROOT / "sql" / "migrations"

try:
    import questionary
except ImportError:
    questionary = None


def _run_sql_file(conn, filepath: Path) -> None:
    """Lê um .sql e executa cada statement (separado por ;)."""
    text = filepath.read_text(encoding="utf-8")
    statements = []
    for part in text.split(";"):
        part = part.strip()
        if not part:
            continue
        lines = [line for line in part.splitlines() if not line.strip().startswith("--")]
        stmt = "\n".join(lines).strip()
        if stmt:
            statements.append(stmt)
    with conn.cursor() as cur:
        for stmt in statements:
            cur.execute(stmt)


def _run_script(name: str, *args: str) -> int:
    """Executa um script em scripts/ e retorna o exit code."""
    path = SCRIPT_DIR / name
    if not path.exists():
        print(f"  Script não encontrado: {path}")
        return 1
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"  # logs aparecem na hora quando rodando pelo menu
    return subprocess.run(
        [sys.executable, str(path), *args],
        cwd=str(ROOT),
        env=env,
    ).returncode


def _ask(pergunta: str, escolhas: list[str], default: str | None = None):
    """Usa questionary se disponível; senão input numérico."""
    if questionary:
        return questionary.select(pergunta, choices=escolhas, default=default).ask()
    print(f"\n  {pergunta}")
    for i, e in enumerate(escolhas, 1):
        print(f"    {i} - {e}")
    print("    0 - Voltar")
    try:
        n = int(input("\n  Opção: ").strip() or "0")
        if n == 0:
            return None
        if 1 <= n <= len(escolhas):
            return escolhas[n - 1]
    except (ValueError, IndexError):
        pass
    return None


# ---------- Bling ----------

def _ver_credenciais_bling():
    """Exibe configuração Bling (sem expor tokens completos)."""
    try:
        from config.settings import get_settings
    except ImportError:
        print("  Erro ao carregar config.")
        return
    s = get_settings()
    tokens_path = Path(s.bling_tokens_file)
    if not tokens_path.is_absolute():
        tokens_path = ROOT / tokens_path
    token_existe = "sim" if tokens_path.exists() else "não"
    print("\n  --- Bling (credenciais) ---")
    print(f"  BLING_OAUTH_BASE:    {s.bling_oauth_base}")
    print(f"  BLING_REDIRECT_URI:  {s.bling_redirect_uri}")
    print(f"  BLING_TOKENS_FILE:   {s.bling_tokens_file} (existe: {token_existe})")
    print(f"  BLING_CLIENT_ID:     {'***' if s.bling_client_id else '(vazio)'}")
    print(f"  BLING_CLIENT_SECRET: {'***' if s.bling_client_secret else '(vazio)'}")
    print(f"  Access token:        {'em arquivo' if token_existe == 'sim' else '(não obtido)'}")
    print()


def menu_bling():
    escolhas = ["Login", "Ver credenciais", "Voltar"]
    while True:
        op = _ask("Bling", escolhas)
        if op is None or op == "Voltar":
            return
        if op == "Login":
            print()
            _run_script("login_bling.py")
        elif op == "Ver credenciais":
            _ver_credenciais_bling()
        input("\n  Enter para continuar...")


# ---------- Database ----------

def _listar_tabelas_sbling(conn) -> list[str]:
    """Retorna lista de tabelas que seguem o padrão sbling_%."""
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES LIKE 'sbling_%'")
        rows = cur.fetchall()
    if not rows:
        return []
    # PyMySQL retorna ((nome,), ...) como tuple ou dict
    first = rows[0]
    if hasattr(first, "keys"):
        key = list(first.keys())[0]
        return [r[key] for r in rows]
    return [r[0] for r in rows]


def _visualizar_tabela(conn, tabela: str, limite: int = 10, max_cell: int = 40):
    """Exibe os primeiros registros da tabela (formatado com tabulate, células truncadas)."""
    try:
        from tabulate import tabulate
    except ImportError:
        tabulate = None
    with conn.cursor() as cur:
        cur.execute(f"SELECT * FROM `{tabela}` LIMIT {limite}")
        rows = cur.fetchall()
        if not rows:
            print(f"  Tabela '{tabela}' vazia.")
            return
        cols = [d[0] for d in cur.description]
    # Trunca valores longos para a tabela não estourar o terminal
    def _cell(v):
        s = str(v) if v is not None else ""
        return (s[: max_cell] + "…") if len(s) > max_cell else s
    rows_trunc = [[_cell(v) for v in r] for r in rows]
    if tabulate:
        print(tabulate(rows_trunc, headers=cols, tablefmt="grid", showindex=False))
    else:
        print("  " + " | ".join(cols))
        for r in rows_trunc:
            print("  " + " | ".join(r))
    print(f"\n  ({len(rows)} registro(s))")


def _menu_db_ver_tabelas():
    try:
        from config.settings import get_settings
        from src.connectors.mysql import get_connection
    except ImportError as e:
        print(f"  Erro: {e}")
        return
    try:
        conn = get_connection()
        tabelas = _listar_tabelas_sbling(conn)
        conn.close()
    except Exception as e:
        print(f"  Erro ao conectar: {e}")
        return
    if not tabelas:
        print("  Nenhuma tabela sbling_* encontrada. Execute o setup do banco (criar tabelas).")
        return
    escolhas = tabelas + ["Voltar"]
    op = _ask("Selecione a tabela para ver os 10 primeiros registros", escolhas)
    if op is None or op == "Voltar":
        return
    try:
        conn = get_connection()
        _visualizar_tabela(conn, op)
        conn.close()
    except Exception as e:
        print(f"  Erro: {e}")
    input("\n  Enter para continuar...")


def _listar_scripts_sql() -> list[tuple[str, Path]]:
    """Retorna lista de (rótulo para menu, path absoluto) dos .sql em sql/migrations."""
    pasta = ROOT / "sql" / "migrations"
    saida = []
    if pasta.exists():
        for path in sorted(pasta.glob("*.sql")):
            saida.append((f"migrations/{path.name}", path))
    return saida


def _menu_db_scripts():
    scripts = _listar_scripts_sql()
    escolhas = ["Criar banco e tabelas (setup_db)"]
    escolhas += [rotulo for rotulo, _ in scripts]
    escolhas.append("Voltar")

    op = _ask("Selecione o script para executar no banco", escolhas)
    if op is None or op == "Voltar":
        return
    if op == "Criar banco e tabelas (setup_db)":
        print()
        _run_script("setup_db.py")
        input("\n  Enter para continuar...")
        return

    # op é o rótulo (ex. "ddl/sync_pointer.sql"); achar o path
    path = None
    for rotulo, p in scripts:
        if rotulo == op:
            path = p
            break
    if path is None:
        print("  Script não encontrado.")
        input("\n  Enter para continuar...")
        return
    try:
        from config.settings import get_settings
        import pymysql
        settings = get_settings()
        kwargs = settings.mysql_connect_kwargs()
        conn = pymysql.connect(**kwargs)
        _run_sql_file(conn, path)
        conn.close()
        print("  Concluído.")
    except Exception as e:
        print(f"  Erro: {e}")
    input("\n  Enter para continuar...")


# ---------- Migrations ----------

def _get_migrations_status() -> list[tuple[str, str, str]] | None:
    """
    Retorna lista de (version, status, applied_at).
    status = "Aplicada" ou "Pendente"; applied_at = data/hora ou "-".
    """
    try:
        from config.settings import get_settings
        import pymysql
    except ImportError:
        return None
    if not MIGRATIONS_DIR.exists():
        return []
    files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not files:
        return []
    try:
        settings = get_settings()
        conn = pymysql.connect(**settings.mysql_connect_kwargs())
        with conn.cursor() as cur:
            try:
                cur.execute("SELECT version, applied_at FROM sbling_schema_version")
                applied_map = {row[0]: (row[1].strftime("%Y-%m-%d %H:%M:%S") if hasattr(row[1], "strftime") else str(row[1])) for row in cur.fetchall()}
            except Exception:
                applied_map = {}
        conn.close()
    except Exception:
        applied_map = {}
    result = []
    for path in files:
        name = path.name
        if name in applied_map:
            result.append((name, "Aplicada", applied_map[name]))
        else:
            result.append((name, "Pendente", "-"))
    return result


def _menu_migrations_verificar():
    """Exibe tabela de migrations com status (Aplicada/Pendente) e data de aplicação."""
    print("\n  --- Migrations (sql/migrations/) ---")
    rows = _get_migrations_status()
    if rows is None:
        print("  Erro ao conectar ao banco ou tabela sbling_schema_version não existe.")
        print("  Execute primeiro o setup do banco ou rode uma migration.")
        input("\n  Enter para continuar...")
        return
    if not rows:
        print("  Nenhum arquivo .sql em sql/migrations/.")
        input("\n  Enter para continuar...")
        return
    try:
        from tabulate import tabulate
        print(tabulate(rows, headers=["Migration", "Status", "Aplicada em"], tablefmt="grid"))
    except ImportError:
        print("  Migration              | Status   | Aplicada em")
        print("  " + "-" * 55)
        for version, status, applied in rows:
            print(f"  {version:<22} | {status:<8} | {applied}")
    n_pendentes = sum(1 for _, s, _ in rows if s == "Pendente")
    n_aplicadas = len(rows) - n_pendentes
    print(f"\n  Total: {n_aplicadas} aplicada(s), {n_pendentes} pendente(s).")
    input("\n  Enter para continuar...")


def _menu_migrations():
    escolhas = [
        "Executar migrations (Migrar)",
        "Verificar migrations (aplicadas vs pendentes)",
        "Voltar",
    ]
    while True:
        op = _ask("Migrations", escolhas)
        if op is None or op == "Voltar":
            return
        if op == "Executar migrations (Migrar)":
            print()
            _run_script("run_migrations.py")
            input("\n  Enter para continuar...")
        elif op == "Verificar migrations (aplicadas vs pendentes)":
            _menu_migrations_verificar()


def _get_status_processado() -> list[tuple] | None:
    """
    Retorna resumo do que foi processado: por entidade, último landing, último arquivo no Bronze, último id no Silver.
    """
    try:
        from config.settings import get_settings
        import pymysql
    except ImportError:
        return None
    try:
        settings = get_settings()
        conn = pymysql.connect(**settings.mysql_connect_kwargs())
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    s.entity_name AS entidade,
                    s.last_run_at AS landing_em,
                    s.last_page AS landing_pagina,
                    s.status AS status,
                    b.last_landing_path AS bronze_ultimo_arquivo,
                    p.last_bronze_id AS silver_ultimo_bronze_id
                FROM sbling_sync_pointer s
                LEFT JOIN sbling_bronze_pointer b ON b.entity_name = s.entity_name
                LEFT JOIN sbling_silver_pointer p ON p.entity_name = s.entity_name
                ORDER BY s.entity_name
            """)
            rows = cur.fetchall()
        conn.close()
    except Exception:
        return None
    # Formatar para exibição
    out = []
    for row in rows:
        entidade = row[0] or "-"
        landing_em = row[1].strftime("%Y-%m-%d %H:%M") if row[1] and hasattr(row[1], "strftime") else (str(row[1])[:16] if row[1] else "-")
        landing_pag = str(row[2]) if row[2] is not None else "-"
        status = row[3] or "-"
        bronze_arquivo = (row[4] or "-")
        if len(bronze_arquivo) > 45:
            bronze_arquivo = bronze_arquivo[:42] + "..."
        silver_id = str(row[5]) if row[5] is not None else "-"
        out.append((entidade, landing_em, landing_pag, status, bronze_arquivo, silver_id))
    return out


def _menu_db_status_processado():
    """Exibe resumo do que foi processado (landing, bronze, silver) por entidade."""
    print("\n  --- O que foi processado (ponteiros) ---")
    rows = _get_status_processado()
    if rows is None:
        print("  Erro ao conectar ao banco ou tabelas de ponteiro não existem.")
        print("  Execute o setup do banco e rode o pipeline ao menos uma vez.")
        input("\n  Enter para continuar...")
        return
    if not rows:
        print("  Nenhuma entidade com ponteiro (sbling_sync_pointer vazia).")
        input("\n  Enter para continuar...")
        return
    try:
        from tabulate import tabulate
        print(tabulate(
            rows,
            headers=["Entidade", "Landing em", "Pág.", "Status", "Bronze último arquivo", "Silver último id Bronze"],
            tablefmt="grid",
            maxcolwidths=[None, None, 5, None, 45, None],
        ))
    except ImportError:
        print("  Entidade   | Landing em          | Pág.  | Status | Bronze (último arquivo)     | Silver id")
        print("  " + "-" * 95)
        for row in rows:
            print(f"  {row[0]:<10} | {row[1]:<19} | {row[2]:<5} | {row[3]:<6} | {row[4]:<28} | {row[5]}")
        print("\n  (Landing = última execução; Bronze = último arquivo carregado; Silver = último id Bronze processado.)")
    input("\n  Enter para continuar...")


def menu_database():
    escolhas = ["Executar scripts", "Migrations", "Ver o que foi processado", "Ver tabelas (sbling_*)", "Testar conexão", "Voltar"]
    while True:
        op = _ask("Database", escolhas)
        if op is None or op == "Voltar":
            return
        if op == "Executar scripts":
            _menu_db_scripts()
        elif op == "Migrations":
            _menu_migrations()
        elif op == "Ver o que foi processado":
            _menu_db_status_processado()
        elif op == "Ver tabelas (sbling_*)":
            _menu_db_ver_tabelas()
        elif op == "Testar conexão":
            print()
            _run_script("test_db.py")
            input("\n  Enter para continuar...")


# ---------- Pipeline ----------

def _get_entity_names() -> list[str]:
    """Lista de nomes de entidades registradas (para o menu)."""
    try:
        from src.entities import get_entities
        return [e["entity_name"] for e in get_entities()]
    except Exception:
        return ["produtos", "pedidos_vendas", "contatos"]


def menu_pipeline():
    op = _ask(
        "Pipeline",
        [
            "Completo (todas entidades, todos os estágios)",
            "Por estágio e entidade (ex: só Bronze de produtos)",
            "Voltar",
        ],
    )
    if op is None or op == "Voltar":
        return

    if op == "Completo (todas entidades, todos os estágios)":
        entity_names = _get_entity_names()
        entity_choices = ["Todas"] + entity_names + ["Voltar"]
        entity = _ask("Entidade (ou Todas)", entity_choices)
        if entity is None or entity == "Voltar":
            input("\n  Enter para continuar...")
            return
        full = _ask("Landing: forçar full (desde página 1, sem filtro por data)?", ["Não", "Sim"])
        args = ["--stage", "all"]
        if entity != "Todas":
            args.extend(["--entity", entity])
        if full == "Sim":
            args.append("--full")
        print()
        _run_script("run_pipeline.py", *args)
        input("\n  Enter para continuar...")
        return

    if op == "Por estágio e entidade (ex: só Bronze de produtos)":
        stages = [
            "Landing",
            "Bronze",
            "Silver",
            "Enrich",
            "Gold",
        ]
        stage_map = {s: s.lower() for s in stages}
        stage = _ask("Estágio", stages + ["Voltar"])
        if stage is None or stage == "Voltar":
            input("\n  Enter para continuar...")
            return
        entity_names = _get_entity_names()
        entity_choices = ["Todas"] + entity_names + ["Voltar"]
        entity = _ask("Entidade", entity_choices)
        if entity is None or entity == "Voltar":
            input("\n  Enter para continuar...")
            return
        args = ["--stage", stage_map[stage]]
        if entity != "Todas":
            args.extend(["--entity", entity])
        print(f"\n  Executando: run_pipeline.py {' '.join(args)}")
        _run_script("run_pipeline.py", *args)
        input("\n  Enter para continuar...")
        return

    input("\n  Enter para continuar...")


# ---------- Main ----------

def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0)

    if not questionary:
        print("  Instale questionary para menus interativos: pip install questionary")
        print("  O menu será exibido com numeração (1, 2, 3...).")
        print()

    while True:
        op = _ask("Bling Sync - Setup", ["Bling", "Database", "Pipeline", "Sair"])
        if op is None or op == "Sair":
            print("  Até logo.")
            break
        if op == "Bling":
            menu_bling()
        elif op == "Database":
            menu_database()
        elif op == "Pipeline":
            menu_pipeline()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  Interrompido.")
        sys.exit(0)
