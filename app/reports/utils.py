from __future__ import annotations

from pathlib import Path


def safe_resolve_under(base_dir: str, path_str: str) -> Path:
    base = Path(base_dir).expanduser().resolve()
    p = Path(path_str).expanduser().resolve()
    if base not in p.parents and base != p:
        raise ValueError("invalid report path")
    return p
