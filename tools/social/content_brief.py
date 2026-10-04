#!/usr/bin/env python3
"""
Content brief generator — reads top trending signals from SQLite and generates
Instagram Reel / YouTube Short briefs via Ollama (llama3.2:3b running locally).

Usage:
  python content_brief.py                         # top 5 signals → content_briefs.json
  python content_brief.py --top 10 --output my_briefs.json
  python content_brief.py --ollama http://192.168.1.50:11434  # remote Ollama server
"""
import argparse
import json
import urllib.request
import sqlite3
from datetime import datetime, timedelta


SYSTEM_PROMPT = """You are a social media content strategist for a real fitness creator.
The creator posts authentic content — their own workout videos, real meal photos, and personal journey.
They are not a brand; they are a person. Generate briefs that feel personal and genuine.
Never suggest staged or fake-looking content. Never exaggerate or invent fitness claims."""


BRIEF_TEMPLATE = """Trending signal:
  Source: {source}
  Title: {title}
  Tags: {tags}

Generate a content brief for one Instagram Reel AND one YouTube Short.

Format your response exactly like this:

## HOOK (first 3 seconds)
<one punchy sentence that stops the scroll>

## YOUR ANGLE
<how the creator connects THIS trend to their own fitness story — make it personal>

## SCRIPT OUTLINE
- <point 1>
- <point 2>
- <point 3>
- <point 4>
- <point 5>

## CAPTION (max 150 chars + CTA)
<caption text>

## HASHTAGS
<10 hashtags: mix broad + niche, space separated>

## BEST POSTING TIME
<day and time with reason>
"""


def get_top_signals(db_path: str, hours: int = 24, limit: int = 10) -> list[dict]:
    conn = sqlite3.connect(db_path)
    cutoff = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
    rows = conn.execute(
        """SELECT source, title, likes + comments + score AS engagement, url, tags
           FROM signals
           WHERE scraped_at > ?
           ORDER BY engagement DESC
           LIMIT ?""",
        (cutoff, limit),
    ).fetchall()
    conn.close()
    return [
        {"source": r[0], "title": r[1], "engagement": r[2], "url": r[3], "tags": r[4] or ""}
        for r in rows
    ]


def generate_brief(signal: dict, ollama_url: str) -> str:
    prompt = BRIEF_TEMPLATE.format(
        source=signal["source"],
        title=signal["title"],
        tags=signal["tags"],
    )
    payload = json.dumps({
        "model": "llama3.2:3b",
        "prompt": prompt,
        "system": SYSTEM_PROMPT,
        "stream": False,
        "options": {"temperature": 0.75, "num_predict": 600},
    }).encode()

    req = urllib.request.Request(
        f"{ollama_url}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            result = json.loads(resp.read())
        return result.get("response", "").strip()
    except Exception as exc:
        return f"[ERROR generating brief: {exc}]"


def print_brief(idx: int, signal: dict, brief: str) -> None:
    width = 72
    print(f"\n{'═' * width}")
    print(f"  Brief #{idx}  |  {signal['source']}")
    print(f"  {signal['title'][:65]}")
    print(f"{'─' * width}")
    print(brief)
    print(f"{'═' * width}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Content Brief Generator (Ollama + Llama 3.2)")
    parser.add_argument("--db", default="trending_signals.db")
    parser.add_argument("--ollama", default="http://localhost:11434")
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--output", default="content_briefs.json")
    args = parser.parse_args()

    signals = get_top_signals(args.db, hours=args.hours, limit=args.top)
    if not signals:
        print(f"[warn] No signals in the last {args.hours}h. Run trend_scout.py first.")
        return

    print(f"[content-brief] Generating {len(signals)} briefs via Ollama at {args.ollama}...")
    print(f"                Model: llama3.2:3b\n")

    briefs = []
    for i, signal in enumerate(signals, 1):
        print(f"[{i}/{len(signals)}] {signal['title'][:70]}...")
        brief_text = generate_brief(signal, args.ollama)
        briefs.append({
            "generated_at": datetime.utcnow().isoformat(),
            "signal": signal,
            "brief": brief_text,
        })
        print_brief(i, signal, brief_text)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(briefs, f, indent=2, ensure_ascii=False)

    print(f"\n[done] {len(briefs)} briefs saved to {args.output}")


if __name__ == "__main__":
    main()
