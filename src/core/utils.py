"""Helpers de tipagem e datas usados pelo core e pelas entidades."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any


def safe_decimal(v: Any) -> Decimal | None:
    if v is None:
        return None
    try:
        return Decimal(str(v))
    except Exception:
        return None


def safe_date(v: Any) -> str | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d")
    s = str(v).split("T")[0].split(" ")[0]
    return s[:10] if len(s) >= 10 else None


def safe_datetime(v: Any) -> str | None:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    s = str(v).replace("T", " ").split(".")[0]
    if len(s) >= 19:
        return s[:19]
    return s if len(s) >= 10 else None
