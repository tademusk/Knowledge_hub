from __future__ import annotations

from app.classify.buckets import BUCKETS, KEYWORDS


def classify_into_buckets(*, title: str, abstract: str | None) -> list[str]:
    hay = f"{title}\n{abstract or ''}".lower()
    hits: list[str] = []

    for bucket in BUCKETS:
        kws = KEYWORDS.get(bucket, [])
        if any(kw in hay for kw in kws):
            hits.append(bucket)

    # Ensure at least one bucket so reports stay structured.
    if not hits:
        hits = ["General AI"]

    # Deduplicate while preserving order.
    seen = set()
    out: list[str] = []
    for b in hits:
        if b in seen:
            continue
        seen.add(b)
        out.append(b)
    return out


def buckets_to_str(buckets: list[str]) -> str:
    return ",".join(buckets)
