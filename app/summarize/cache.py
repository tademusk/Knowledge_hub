from __future__ import annotations

import hashlib
import json
from pathlib import Path


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def cache_key(*, window: str, bucket: str, paper_ids: list[str]) -> str:
    base = window + "|" + bucket + "|" + "|".join(paper_ids)
    return _digest(base)


def cache_key_parts(*parts: str) -> str:
    base = "|".join([p for p in parts if p is not None])
    return _digest(base)


def load_cached_summary(cache_dir: str, *, key: str) -> str | None:
    path = Path(cache_dir) / f"summary_{key}.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("summary")
    except Exception:
        return None


def save_cached_summary(cache_dir: str, *, key: str, summary: str) -> None:
    Path(cache_dir).mkdir(parents=True, exist_ok=True)
    path = Path(cache_dir) / f"summary_{key}.json"
    payload = {"summary": summary}
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")
