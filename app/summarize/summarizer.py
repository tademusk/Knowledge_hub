from __future__ import annotations

from app.summarize.openai_client import OpenAIClient


def summarize_bucket(
    *,
    client: OpenAIClient,
    model: str,
    bucket: str,
    papers: list[dict],
) -> str:
    # papers: [{title, abstract, arxiv_id}]
    lines: list[str] = []
    for p in papers:
        t = (p.get("title") or "").strip()
        a = (p.get("abstract") or "").strip()
        aid = (p.get("arxiv_id") or "").strip()
        if not t:
            continue
        if a:
            lines.append(f"- {t} ({aid})\n  Abstract: {a}")
        else:
            lines.append(f"- {t} ({aid})")

    content = "\n".join(lines) if lines else "(no papers)"

    messages = [
        {
            "role": "system",
            "content": "You are a research analyst. Write concise, practical summaries for a finance + AI research team.",
        },
        {
            "role": "user",
            "content": (
                f"Write Key themes for the bucket: {bucket}.\n\n"
                "Constraints:\n"
                "- Plain English\n"
                "- 4-6 bullet points\n"
                "- Mention 1-2 concrete takeaways for product/investment research\n"
                "- Do not exceed 120 words\n\n"
                "Formatting:\n"
                "- Output ONLY the bullet text, one bullet per line\n"
                "- Do not include a title/header\n"
                "- Do not use Markdown bold/italics (no **, no *)\n"
                "- Do not prefix with '-', '*', or numbering\n\n"
                "Papers:\n"
                f"{content}"
            ),
        },
    ]

    return client.chat(model=model, messages=messages, temperature=0.2)


def summarize_paper(
    *,
    client: OpenAIClient,
    model: str,
    title: str,
    abstract: str | None,
) -> str:
    t = (title or "").strip()
    a = (abstract or "").strip()

    messages = [
        {
            "role": "system",
            "content": "You are a finance + AI research analyst. You summarize papers for fast triage.",
        },
        {
            "role": "user",
            "content": (
                "Summarize this paper for a busy research team.\n\n"
                "Output format:\n"
                "- 3-5 bullets, one per line\n"
                "- Plain English\n"
                "- No markdown symbols (no **, no *, no numbering)\n"
                "- Each bullet <= 20 words\n\n"
                f"Title: {t}\n"
                f"Abstract: {a or '(missing)'}\n"
            ),
        },
    ]

    return client.chat(model=model, messages=messages, temperature=0.2)
