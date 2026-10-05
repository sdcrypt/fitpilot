#!/usr/bin/env python3
"""
Trend scout — pulls trending signals from YouTube, Google Trends, Reddit, and Instagram.
Saves all results to SQLite (trending_signals.db) for the content-brief generator.

Usage:
  python trend_scout.py --youtube-key YOUR_KEY
  python trend_scout.py --skip-ig --skip-reddit   # trends + youtube only
"""
import argparse
import json
import os
import sqlite3
from datetime import datetime


# ── YouTube Data API v3 ────────────────────────────────────────────────────────

def scout_youtube(api_key: str, max_results: int = 20) -> list[dict]:
    """Trending fitness/health videos (category 17 = Sports)."""
    import urllib.request

    url = (
        "https://www.googleapis.com/youtube/v3/videos"
        f"?part=snippet,statistics"
        f"&chart=mostPopular"
        f"&regionCode=US"
        f"&videoCategoryId=17"
        f"&maxResults={max_results}"
        f"&key={api_key}"
    )
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read())

    results = []
    for item in data.get("items", []):
        snippet = item["snippet"]
        stats = item.get("statistics", {})
        results.append({
            "source": "youtube",
            "title": snippet["title"],
            "score": int(stats.get("viewCount", 0)),
            "likes": int(stats.get("likeCount", 0) or 0),
            "comments": int(stats.get("commentCount", 0) or 0),
            "url": f"https://youtube.com/watch?v={item['id']}",
            "tags": ",".join(snippet.get("tags", [])[:10]),
            "channel": snippet["channelTitle"],
        })
    return results


# ── Google Trends ──────────────────────────────────────────────────────────────

TREND_KEYWORDS = [
    "fitness", "workout", "nutrition", "weight loss",
    "gym motivation", "healthy meals", "protein",
]

def scout_google_trends(keywords: list[str] | None = None) -> list[dict]:
    """Rising search queries related to fitness over the past 7 days."""
    from pytrends.request import TrendReq

    keywords = keywords or TREND_KEYWORDS
    pytrends = TrendReq(hl="en-US", tz=360)
    results = []

    for kw in keywords:
        try:
            pytrends.build_payload([kw], timeframe="now 7-d")
            related = pytrends.related_queries()
            rising = related.get(kw, {}).get("rising")
            if rising is not None and not rising.empty:
                for _, row in rising.head(8).iterrows():
                    results.append({
                        "source": "google_trends",
                        "title": row["query"],
                        "score": int(row["value"]),
                        "parent_keyword": kw,
                    })
        except Exception as exc:
            print(f"[warn] Google Trends '{kw}': {exc}")

    return results


# ── Reddit ─────────────────────────────────────────────────────────────────────

SUBREDDITS = ["fitness", "nutrition", "bodybuilding", "loseit", "gainit", "running"]

def scout_reddit(subreddits: list[str] | None = None, limit: int = 20) -> list[dict]:
    """Hot posts from fitness subreddits. Needs REDDIT_CLIENT_ID + REDDIT_CLIENT_SECRET env vars."""
    import praw

    reddit = praw.Reddit(
        client_id=os.environ["REDDIT_CLIENT_ID"],
        client_secret=os.environ["REDDIT_CLIENT_SECRET"],
        user_agent="fitpilot-content-scout/1.0",
    )
    subreddits = subreddits or SUBREDDITS
    results = []

    for sub_name in subreddits:
        try:
            sub = reddit.subreddit(sub_name)
            for post in sub.hot(limit=limit):
                if post.stickied:
                    continue
                results.append({
                    "source": f"reddit/r/{sub_name}",
                    "title": post.title,
                    "score": post.score,
                    "comments": post.num_comments,
                    "url": f"https://reddit.com{post.permalink}",
                })
        except Exception as exc:
            print(f"[warn] Reddit r/{sub_name}: {exc}")

    return results


# ── Instagram (Instaloader) ────────────────────────────────────────────────────

IG_HASHTAGS = [
    "fitness", "workout", "gymlife", "nutrition", "healthylifestyle",
    "fitnessmotivation", "bodybuilding", "healthyfood", "fatloss",
]

def scout_instagram(hashtags: list[str] | None = None, post_limit: int = 15) -> list[dict]:
    """Recent top posts for fitness hashtags. No login needed for public data."""
    import instaloader
    import time

    hashtags = hashtags or IG_HASHTAGS
    L = instaloader.Instaloader(
        quiet=True,
        download_pictures=False,
        download_videos=False,
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
    )
    results = []

    for tag in hashtags:
        try:
            hashtag = instaloader.Hashtag.from_name(L.context, tag)
            count = 0
            for post in hashtag.get_posts():
                if count >= post_limit:
                    break
                caption = (post.caption or "")[:300]
                results.append({
                    "source": f"instagram/#{tag}",
                    "title": caption,
                    "likes": post.likes,
                    "comments": post.comments,
                    "url": f"https://instagram.com/p/{post.shortcode}/",
                    "tags": ",".join(list(post.caption_hashtags)[:10]),
                })
                count += 1
            time.sleep(2)  # be polite to IG rate limits
        except Exception as exc:
            print(f"[warn] IG #{tag}: {exc}")

    return results


# ── SQLite storage ─────────────────────────────────────────────────────────────

def purge_old_signals(conn: sqlite3.Connection, keep_days: int = 2) -> None:
    """Delete trend signals older than keep_days. Analytics data is never touched."""
    from datetime import timedelta
    cutoff = (datetime.utcnow() - timedelta(days=keep_days)).isoformat()
    deleted = conn.execute(
        "DELETE FROM signals WHERE scraped_at < ?", (cutoff,)
    ).rowcount
    conn.commit()
    if deleted:
        print(f"[cleanup] Purged {deleted} signals older than {keep_days} days")


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS signals (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            scraped_at  TEXT NOT NULL,
            source      TEXT NOT NULL,
            title       TEXT NOT NULL,
            score       INTEGER DEFAULT 0,
            likes       INTEGER DEFAULT 0,
            comments    INTEGER DEFAULT 0,
            url         TEXT DEFAULT '',
            tags        TEXT DEFAULT '',
            extra       TEXT DEFAULT '{}'
        )
    """)
    conn.commit()
    return conn


def save_signals(conn: sqlite3.Connection, signals: list[dict]) -> None:
    now = datetime.utcnow().isoformat()
    known_cols = {"source", "title", "score", "likes", "comments", "url", "tags"}
    for s in signals:
        extra = {k: v for k, v in s.items() if k not in known_cols}
        conn.execute(
            """INSERT INTO signals (scraped_at, source, title, score, likes, comments, url, tags, extra)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                now,
                s.get("source", ""),
                s.get("title", ""),
                int(s.get("score", s.get("views", 0)) or 0),
                int(s.get("likes", 0) or 0),
                int(s.get("comments", 0) or 0),
                s.get("url", ""),
                s.get("tags", ""),
                json.dumps(extra),
            ),
        )
    conn.commit()


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Trend Scout for health/fitness content")
    parser.add_argument("--youtube-key", default=os.environ.get("YOUTUBE_API_KEY"))
    parser.add_argument("--skip-ig", action="store_true")
    parser.add_argument("--skip-reddit", action="store_true")
    parser.add_argument("--skip-trends", action="store_true")
    parser.add_argument("--db", default="trending_signals.db")
    args = parser.parse_args()

    conn = init_db(args.db)
    purge_old_signals(conn, keep_days=2)
    all_signals: list[dict] = []

    if args.youtube_key:
        print("[youtube] Scouting trending fitness videos...")
        all_signals += scout_youtube(args.youtube_key)
        print(f"          → {len(all_signals)} signals")
    else:
        print("[youtube] Skipped — set YOUTUBE_API_KEY or pass --youtube-key")

    if not args.skip_trends:
        print("[trends]  Scouting Google Trends rising queries...")
        before = len(all_signals)
        all_signals += scout_google_trends()
        print(f"          → {len(all_signals) - before} new signals")

    if not args.skip_reddit:
        print("[reddit]  Scouting hot posts...")
        before = len(all_signals)
        all_signals += scout_reddit()
        print(f"          → {len(all_signals) - before} new signals")

    if not args.skip_ig:
        print("[instagram] Scouting hashtags (slow — rate limiting in effect)...")
        before = len(all_signals)
        all_signals += scout_instagram()
        print(f"            → {len(all_signals) - before} new signals")

    save_signals(conn, all_signals)
    print(f"\n[done] Saved {len(all_signals)} signals to {args.db}")


if __name__ == "__main__":
    main()
