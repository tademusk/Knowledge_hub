from __future__ import annotations

from pathlib import Path

import httpx


def _safe_filename(arxiv_id: str) -> str:
    # Keep version suffix, replace slashes just in case.
    return arxiv_id.replace("/", "_")


def download_pdf(*, pdf_url: str, arxiv_id: str, dest_dir: str, timeout_s: float = 90.0) -> str:
    Path(dest_dir).mkdir(parents=True, exist_ok=True)
    filename = f"{_safe_filename(arxiv_id)}.pdf"
    path = Path(dest_dir) / filename

    headers = {"User-Agent": "knowledge-hub-mvp/0.1"}
    with httpx.stream("GET", pdf_url, timeout=timeout_s, headers=headers, follow_redirects=True) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for chunk in r.iter_bytes():
                if chunk:
                    f.write(chunk)

    return str(path)
