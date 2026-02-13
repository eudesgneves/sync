#!/usr/bin/env python3
"""
Busca um produto por ID na API Bling (GET /Api/v3/produtos/{id}).
Retorna o JSON completo do produto (estrutura, marca, categoria, etc.),
diferente da listagem que traz só resumo.

Uso: python scripts/get_produto.py <id_produto>
Ex.: python scripts/get_produto.py 16582338036
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.connectors.bling import BlingClient, BlingAPIError


def main():
    if len(sys.argv) < 2:
        print("Uso: python scripts/get_produto.py <id_produto>", file=sys.stderr)
        sys.exit(1)
    id_produto = sys.argv[1].strip()
    try:
        client = BlingClient()
        data = client.get_produto(id_produto)
        print(json.dumps(data, ensure_ascii=False, indent=2))
    except BlingAPIError as e:
        print(f"Erro API Bling: {e}", file=sys.stderr)
        if e.body:
            print(json.dumps(e.body, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
