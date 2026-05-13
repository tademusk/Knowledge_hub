from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from html import escape
import logging
import httpx

from sqlalchemy.orm import Session

from app.classify.buckets import BUCKETS
from app.db.models import Paper, Report
from app.settings import settings
from app.summarize.cache import cache_key_parts, load_cached_summary, save_cached_summary
from app.summarize.openai_client import OpenAIClient
from app.summarize.summarizer import summarize_paper


logger = logging.getLogger(__name__)


def _clean_bullet(line: str) -> str:
    s = (line or "").strip()
    if not s:
        return ""

    # Strip common bullet prefixes.
    for prefix in ("- ", "* ", "• ", "\u2022 "):
        if s.startswith(prefix):
            s = s[len(prefix) :].strip()
            break

    # Strip simple numbered bullets.
    if len(s) >= 3 and s[0].isdigit():
        # e.g. "1. foo", "2) bar"
        if s[1:3] in (". ", ") "):
            s = s[3:].strip()

    # Remove markdown emphasis markers.
    s = s.replace("**", "").replace("__", "")
    if s.startswith("*") and s.endswith("*") and len(s) > 2:
        s = s.strip("*").strip()

    # Drop redundant headings that models sometimes include.
    lowered = s.lower()
    if lowered.endswith("key themes:") or lowered == "key themes":
        return ""

    return s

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


def _ensure_cache_dir() -> Path:
    base = Path(settings.data_dir)
    out = base / "cache"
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


def _llm_client() -> OpenAIClient | None:
    if not settings.openai_api_key:
        return None
    return OpenAIClient(api_key=settings.openai_api_key, base_url=settings.openai_base_url)


def generate_report(db: Session, *, window: str) -> Report:
    if window not in WINDOW_TO_DAYS:
        raise ValueError("unsupported window")

    since = datetime.utcnow() - timedelta(days=WINDOW_TO_DAYS[window])
    # Prefer published_at for time windows; fallback to ingested_at.
    # This makes reports reflect "new in the window" rather than "newly ingested".
    from sqlalchemy import func as sa_func

    window_ts = sa_func.coalesce(Paper.published_at, Paper.ingested_at)
    papers = db.query(Paper).filter(window_ts >= since).order_by(window_ts.desc()).all()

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
    # Printable HTML report. If OpenAI is configured, generate short bucket summaries.
    client = _llm_client()
    cache_dir = str(_ensure_cache_dir())

    sections: list[str] = []
    for bucket, items in grouped.items():
        items = items[:12]
        cards: list[str] = []
        if not items:
            cards.append("<div class='paper empty'>No papers in this window yet.</div>")
        for p in items:
            title = escape(p.title or "")
            date = _fmt_dt(p.published_at) or _fmt_dt(p.ingested_at)
            aid = escape(p.arxiv_id or "")

            pdf_btn = ""
            if p.pdf_url:
                pdf_btn = (
                    f"<button type='button' class='pdf-btn' data-arxiv-id='{aid}'"
                    f" title='Open PDF'>View PDF</button>"
                )

            ext = ""
            if p.pdf_url:
                ext = f"<a class='ext' href='{escape(p.pdf_url)}' target='_blank' rel='noreferrer'>Open externally</a>"

            # Per-paper AI summary (cached).
            ai_html = ""
            if client:
                key = cache_key_parts("paper", settings.openai_model, p.arxiv_id)
                cached = load_cached_summary(cache_dir, key=key)
                if cached:
                    summary_text = cached
                else:
                    try:
                        summary_text = summarize_paper(
                            client=client,
                            model=settings.openai_model,
                            title=p.title,
                            abstract=p.abstract,
                        )
                        if summary_text:
                            save_cached_summary(cache_dir, key=key, summary=summary_text)
                    except httpx.HTTPStatusError as e:
                        status = getattr(e.response, "status_code", None)
                        detail = ""
                        try:
                            data = e.response.json()
                            detail = (
                                (data.get("error") or {}).get("message")
                                or data.get("message")
                                or ""
                            ).strip()
                        except Exception:
                            detail = (getattr(e.response, "text", "") or "").strip()

                        label = f"HTTP {status}" if status else "HTTP error"
                        msg = f"AI summary unavailable ({label})."
                        if detail:
                            msg = msg.rstrip(".") + f": {detail}"
                        logger.exception("paper_summary_http_error arxiv_id=%s", p.arxiv_id)
                        summary_text = msg
                    except Exception:
                        logger.exception("paper_summary_failed arxiv_id=%s", p.arxiv_id)
                        summary_text = "AI summary unavailable (unexpected error)."

                bullets = [_clean_bullet(line) for line in (summary_text or "").splitlines()]
                bullets = [b for b in bullets if b]
                if bullets:
                    ai_html = "<div class='ai'><div class='ai-k'>AI summary</div><ul class='ai-ul'>" + "".join(
                        f"<li>{escape(b)}</li>" for b in bullets[:5]
                    ) + "</ul></div>"
                elif summary_text.strip():
                    ai_html = f"<div class='ai'><div class='ai-k'>AI summary</div><div class='ai-p'>{escape(summary_text.strip())}</div></div>"
                else:
                    ai_html = "<div class='ai off'><div class='ai-k'>AI summary</div><div class='ai-p'>Empty response.</div></div>"
            else:
                ai_html = "<div class='ai off'><div class='ai-k'>AI summary</div><div class='ai-p'>Not configured.</div></div>"

            cards.append(
                "<article class='paper'>"
                f"<div class='paper-top'><div class='t'>{title}</div>"
                f"<div class='paper-actions'>{pdf_btn}{ext}</div></div>"
                f"<div class='m'>{date} &middot; {aid}</div>"
                f"{ai_html}"
                "</article>"
            )

        sections.append(f"<section><h2>{bucket}</h2><div class='papers'>{''.join(cards)}</div></section>")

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
       .papers {{ margin: 12px 0 0; display: grid; gap: 12px; }}
       .paper {{ border: 1px solid rgba(11,18,32,0.08); border-radius: 10px; padding: 12px; background: linear-gradient(180deg, #ffffff, #fbfcff); }}
       .paper.empty {{ color: #6a7690; background: #fff; }}
       .paper-top {{ display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; }}
       .paper-actions {{ display:flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }}
       .t {{ font-weight: 600; }}
       .m {{ color: #6a7690; font-size: 12px; margin-top: 4px; }}
       .pdf-btn {{ appearance:none; border: 1px solid rgba(37, 99, 235, 0.30); background: rgba(37, 99, 235, 0.07); color: #173a7a; padding: 8px 10px; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 12px; }}
       .pdf-btn:hover {{ border-color: rgba(37, 99, 235, 0.52); background: rgba(37, 99, 235, 0.10); }}
       a.ext {{ font-size: 12px; padding: 8px 10px; border-radius: 8px; border: 1px solid rgba(11,18,32,0.10); background: rgba(255,255,255,0.9); color: #0b5bd3; }}
       a.ext:hover {{ border-color: rgba(11,18,32,0.18); text-decoration: none; }}
       a {{ color: #0b5bd3; text-decoration: none; }}
       a:hover {{ text-decoration: underline; }}
       .ai {{ margin-top: 10px; padding-top: 10px; border-top: 1px dashed rgba(11,18,32,0.12); }}
       .ai-k {{ font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #22304a; }}
       .ai-p {{ margin-top: 6px; color: #33415c; line-height: 1.55; font-size: 13px; }}
       .ai-ul {{ margin: 8px 0 0; padding-left: 18px; }}
       .ai-ul li {{ margin: 7px 0; color: #22304a; line-height: 1.55; font-size: 13px; }}
       .ai.off .ai-p {{ color: #6a7690; }}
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
