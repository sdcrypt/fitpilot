#!/usr/bin/env python3
"""
Viral Finder — surfaces the actual trending posts, videos, and threads
with direct clickable links so you can watch/read them before creating your own.

Reads from trending_signals.db (populated by trend_scout.py) and generates
a viral_report.md with real examples grouped by platform.

For Reddit it also fetches the top 3 comments so you can see exactly
what the audience is reacting to — that is the real content insight.

Usage:
  python viral_finder.py
  python viral_finder.py --top 8 --hours 24 --output viral_report.md
"""
import argparse
import json
import os
import sqlite3
import urllib.request
import urllib.parse
from datetime import datetime, timedelta


# ── Fetch top comments for a Reddit post ──────────────────────────────────────

def fetch_reddit_comments(permalink: str, limit: int = 3) -> list[str]:
    """Pull top-voted comments from a Reddit post (no auth needed for public posts)."""
    try:
        url = f"https://www.reddit.com{permalink}.json?limit=5&sort=top"
        req = urllib.request.Request(url, headers={"User-Agent": "fitpilot-viral-finder/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
        comments = data[1]["data"]["children"]
        top = []
        for c in comments:
            body = c["data"].get("body", "").strip()
            if body and body != "[deleted]" and body != "[removed]":
                top.append(body[:200])
            if len(top) >= limit:
                break
        return top
    except Exception:
        return []


# ── Fetch YouTube video description ───────────────────────────────────────────

def fetch_youtube_description(video_id: str, api_key: str) -> str:
    """Fetch the video description to understand the hook and structure."""
    try:
        url = (
            "https://www.googleapis.com/youtube/v3/videos"
            f"?part=snippet&id={video_id}&key={api_key}"
        )
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read())
        items = data.get("items", [])
        if items:
            desc = items[0]["snippet"].get("description", "")
            return desc[:300].strip()
    except Exception:
        pass
    return ""


# ── Load top signals from DB ───────────────────────────────────────────────────

def load_top_signals(db_path: str, hours: int = 24, per_source_limit: int = 5) -> dict[str, list[dict]]:
    """Load top signals grouped by platform, ranked by engagement."""
    conn = sqlite3.connect(db_path)
    cutoff = (datetime.utcnow() - timedelta(hours=hours)).isoformat()

    rows = conn.execute(
        """SELECT source, title, likes + comments + score AS engagement,
                  likes, comments, score, url, tags, scraped_at
           FROM signals
           WHERE scraped_at > ? AND url != ''
           ORDER BY engagement DESC""",
        (cutoff,),
    ).fetchall()
    conn.close()

    grouped: dict[str, list[dict]] = {}
    counts: dict[str, int] = {}

    for r in rows:
        source = r[0]
        platform = source.split("/")[0]  # "youtube", "reddit", "instagram", "google_trends"

        counts[platform] = counts.get(platform, 0)
        if counts[platform] >= per_source_limit:
            continue
        counts[platform] += 1

        grouped.setdefault(platform, []).append({
            "source": source,
            "title": r[1],
            "engagement": r[2],
            "likes": r[3],
            "comments": r[4],
            "score": r[5],
            "url": r[6],
            "tags": r[7],
            "scraped_at": r[8],
        })

    return grouped


# ── Enrich Reddit signals with top comments ───────────────────────────────────

def enrich_reddit(signals: list[dict]) -> list[dict]:
    """Add top comments to Reddit signals so you understand the conversation."""
    import time
    for s in signals:
        if "reddit.com" in s.get("url", ""):
            permalink = s["url"].replace("https://reddit.com", "")
            s["top_comments"] = fetch_reddit_comments(permalink)
            time.sleep(1)  # polite delay
    return signals


# ── Generate markdown report ───────────────────────────────────────────────────

PLATFORM_EMOJI = {
    "youtube": "▶️  YouTube",
    "instagram": "📸 Instagram",
    "reddit": "💬 Reddit",
    "google_trends": "📈 Google Trends",
}

def format_number(n: int) -> str:
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(n)


def build_report(grouped: dict[str, list[dict]], report_date: str) -> str:
    lines = []
    lines.append(f"# FitPilot — Viral Inspiration Report")
    lines.append(f"**Generated:** {report_date}")
    lines.append(f"**Purpose:** Watch / read these before creating your content today.\n")
    lines.append("---\n")

    platform_order = ["youtube", "instagram", "reddit", "google_trends"]

    for platform in platform_order:
        signals = grouped.get(platform, [])
        if not signals:
            continue

        label = PLATFORM_EMOJI.get(platform, platform.upper())
        lines.append(f"## {label}\n")

        for i, s in enumerate(signals, 1):
            title = s["title"][:120] if s["title"] else "(no title)"
            url = s["url"]

            lines.append(f"### {i}. {title}")

            # Engagement stats
            stats = []
            if s["likes"]:
                stats.append(f"👍 {format_number(s['likes'])}")
            if s["comments"]:
                stats.append(f"💬 {format_number(s['comments'])}")
            if s["score"] and platform not in ("instagram",):
                stats.append(f"⬆️ {format_number(s['score'])}")
            if stats:
                lines.append("  " + "  |  ".join(stats))

            # Direct link
            if url:
                if platform == "youtube":
                    lines.append(f"  🔗 **[Watch on YouTube]({url})**")
                elif platform == "instagram":
                    lines.append(f"  🔗 **[View on Instagram]({url})**")
                elif platform == "reddit":
                    lines.append(f"  🔗 **[Read thread on Reddit]({url})**")

            # Source hashtag (Instagram)
            if platform == "instagram" and s["source"]:
                tag = s["source"].replace("instagram/", "")
                lines.append(f"  Hashtag: `{tag}`")

            # Tags
            if s["tags"]:
                tag_list = s["tags"].split(",")[:6]
                lines.append(f"  Tags: {' '.join(tag_list)}")

            # Reddit top comments — the real insight
            if platform == "reddit" and s.get("top_comments"):
                lines.append(f"\n  **Why people love it (top comments):**")
                for comment in s["top_comments"]:
                    snippet = comment[:150].replace("\n", " ")
                    lines.append(f"  > {snippet}")

            lines.append("")

        lines.append("---\n")

    # Google Trends — no links, just rising queries
    if "google_trends" in grouped:
        lines.append("## 📈 Google Trends — Rising Searches\n")
        lines.append("These are search queries spiking right now. People are actively looking for this content.\n")
        for s in grouped["google_trends"]:
            lines.append(f"- **{s['title']}** — score {s['score']}")
        lines.append("")

    lines.append("---")
    lines.append("*Use these as inspiration only — always add your own real photos and personal story.*")

    return "\n".join(lines)


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Viral Finder — surfaces real trending content with links")
    parser.add_argument("--db", default="trending_signals.db")
    parser.add_argument("--top", type=int, default=5, help="Top N items per platform")
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--output", default="viral_report.md")
    parser.add_argument("--reddit-comments", action="store_true", default=True,
                        help="Fetch top Reddit comments (adds ~3s per post)")
    parser.add_argument("--no-reddit-comments", action="store_false", dest="reddit_comments")
    args = parser.parse_args()

    if not os.path.exists(args.db):
        print(f"[error] Database not found: {args.db}")
        print("        Run trend_scout.py first to populate it.")
        return

    print(f"[viral-finder] Loading top {args.top} signals per platform from last {args.hours}h...")
    grouped = load_top_signals(args.db, hours=args.hours, per_source_limit=args.top)

    total = sum(len(v) for v in grouped.values())
    if total == 0:
        print("[warn] No signals found. Run trend_scout.py first.")
        return

    print(f"[viral-finder] Found {total} signals across {len(grouped)} platforms")

    if args.reddit_comments and "reddit" in grouped:
        print("[viral-finder] Fetching Reddit top comments...")
        grouped["reddit"] = enrich_reddit(grouped["reddit"])

    report_date = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    report = build_report(grouped, report_date)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"[done] Viral report saved to {args.output}")
    print(f"       Open it and click the links to see what's actually trending today.")


if __name__ == "__main__":
    main()
