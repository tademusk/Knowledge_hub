from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from app.classify.buckets import BUCKETS
from app.db.models import Paper, Report
from app.settings import settings


WINDOW_TO_DAYS: dict[str, int] = {
    "1d": 1,
    "7d": 7,
    "1m": 30,
    "3m": 90,
    "6m": 180,
    "1y": 365,
}


def _ensure_reports_dir() -> Path:
    base = Path(settings.data_dir)
    out = base / "reports"
    out.mkdir(parents=True, exist_ok=True)
    return out


def _now_id() -> str:
    return datetime.utcnow().strftime("%Y%m%d_%H%M%S")


def _fmt_dt(dt: datetime | None) -> str:
    if not dt:
        return ""
    return dt.strftime("%Y-%m-%d")


def _parse_buckets(buckets: str | None) -> list[str]:
    if not buckets:
        return []
    return [b.strip() for b in buckets.split(",") if b.strip()]


def generate_report(db: Session, *, window: str) -> Report:
    if window not in WINDOW_TO_DAYS:
        raise ValueError("unsupported window")

    since = datetime.utcnow() - timedelta(days=WINDOW_TO_DAYS[window])
    papers = (
        db.query(Paper)
        .filter(Paper.ingested_at >= since)
        .order_by(Paper.ingested_at.desc())
        .all()
    )

    grouped: dict[str, list[Paper]] = {b: [] for b in BUCKETS}
    for p in papers:
        for b in _parse_buckets(p.buckets) or [BUCKETS[0]]:
            if b in grouped:
                grouped[b].append(p)

    report_id = _now_id()
    out_dir = _ensure_reports_dir()
    report_path = out_dir / f"report_{window}_{report_id}.html"

    html = _render_html(window=window, since=since, grouped=grouped)
    report_path.write_text(html, encoding="utf-8")

    row = Report(window=window, report_path=str(report_path))
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def _render_html(*, window: str, since: datetime, grouped: dict[str, list[Paper]]) -> str:
    # Simple, printable HTML report. LLM summaries are wired later.
    sections: list[str] = []
    for bucket, items in grouped.items():
        items = items[:12]
        lis = []
        for p in items:
            link = p.pdf_url or ""
            title = (p.title or "").replace("<", "&lt;").replace(">", "&gt;")
            date = _fmt_dt(p.published_at) or _fmt_dt(p.ingested_at)
            li = f"<li><div class='t'>{title}</div><div class='m'>{date} &middot; {p.arxiv_id} &middot; <a href='{link}' target='_blank' rel='noreferrer'>arXiv</a></div></li>"
            lis.append(li)
        if not lis:
            lis.append("<li class='empty'>No papers in this window yet.</li>")
        sections.append(
            f"<section><h2>{bucket}</h2><ul class='papers'>{''.join(lis)}</ul>"
            f"<div class='summary'><h3>Key themes</h3><p>Summary generation will be added after ingestion + classification are stable.</p></div></section>"
        )

    return f"""<!doctype html>
<html lang='en'>
  <head>
    <meta charset='utf-8' />
    <meta name='viewport' content='width=device-width, initial-scale=1' />
    <title>Knowledge Hub Report ({window})</title>
    <link rel='preconnect' href='https://fonts.googleapis.com' />
    <link rel='preconnect' href='https://fonts.gstatic.com' crossorigin />
    <link href='https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap' rel='stylesheet' />
    <style>
      body {{ margin: 0; font-family: Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Arial; color: #0b1220; background: #f7f9fc; }}
      .wrap {{ max-width: 980px; margin: 0 auto; padding: 28px 18px 54px; }}
      header {{ display:flex; justify-content: space-between; align-items: baseline; gap: 12px; }}
      h1 {{ margin: 0; font-size: 18px; letter-spacing: 0.2px; }}
      .meta {{ color: #56627a; font-size: 12px; }}
      section {{ margin-top: 18px; background: #fff; border: 1px solid rgba(11,18,32,0.08); border-radius: 10px; padding: 16px; }}
      h2 {{ margin: 0; font-size: 14px; letter-spacing: 0.06em; text-transform: uppercase; color: #22304a; }}
      .papers {{ margin: 10px 0 0; padding-left: 18px; }}
      .papers li {{ margin: 10px 0; }}
      .papers li.empty {{ color: #6a7690; }}
      .t {{ font-weight: 600; }}
      .m {{ color: #6a7690; font-size: 12px; margin-top: 4px; }}
      a {{ color: #0b5bd3; text-decoration: none; }}
      a:hover {{ text-decoration: underline; }}
      .summary {{ margin-top: 12px; border-top: 1px dashed rgba(11,18,32,0.12); padding-top: 12px; }}
      .summary h3 {{ margin: 0 0 6px; font-size: 13px; }}
      .summary p {{ margin: 0; color: #33415c; line-height: 1.5; font-size: 13px; }}
      @media print {{ body {{ background: #fff; }} section {{ break-inside: avoid; }} }}
    </style>
  </head>
  <body>
    <div class='wrap'>
      <header>
        <h1>Knowledge Hub Report</h1>
        <div class='meta'>Window: {window} &middot; Since: {since.strftime('%Y-%m-%d')} &middot; Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}</div>
      </header>
      {''.join(sections)}
    </div>
  </body>
</html>"""
