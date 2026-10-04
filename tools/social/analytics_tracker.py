#!/usr/bin/env python3
"""
Analytics tracker — pulls your own YouTube channel and Instagram account stats
and saves them to SQLite so you can see what content actually performs for YOUR audience.

YouTube: uses the official Data API v3 (free).
Instagram: uses the official Graph API (free, requires Creator/Business account).

Usage:
  python analytics_tracker.py --youtube-key KEY --channel-id UCxxxxxxx
  python analytics_tracker.py --ig-token TOKEN --ig-user-id 123456
"""
import argparse
import json
import os
import sqlite3
import urllib.parse
import urllib.request
from datetime import datetime


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS my_posts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            fetched_at    TEXT NOT NULL,
            platform      TEXT NOT NULL,
            post_id       TEXT NOT NULL,
            title         TEXT DEFAULT '',
            post_type     TEXT DEFAULT '',
            published_at  TEXT DEFAULT '',
            views         INTEGER DEFAULT 0,
            likes         INTEGER DEFAULT 0,
            comments      INTEGER DEFAULT 0,
            shares        INTEGER DEFAULT 0,
            reach         INTEGER DEFAULT 0,
            url           TEXT DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS channel_stats (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            fetched_at    TEXT NOT NULL,
            platform      TEXT NOT NULL,
            subscribers   INTEGER DEFAULT 0,
            total_views   INTEGER DEFAULT 0,
            video_count   INTEGER DEFAULT 0,
            followers     INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    return conn


def fetch_youtube_channel(api_key: str, channel_id: str) -> dict:
    url = (
        "https://www.googleapis.com/youtube/v3/channels"
        f"?part=statistics&id={channel_id}&key={api_key}"
    )
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read())
    items = data.get("items", [])
    if not items:
        raise ValueError(f"Channel not found: {channel_id}")
    stats = items[0]["statistics"]
    return {
        "subscribers": int(stats.get("subscriberCount", 0)),
        "total_views": int(stats.get("viewCount", 0)),
        "video_count": int(stats.get("videoCount", 0)),
    }


def fetch_youtube_recent_videos(api_key: str, channel_id: str, max_results: int = 20) -> list[dict]:
    url = (
        "https://www.googleapis.com/youtube/v3/channels"
        f"?part=contentDetails&id={channel_id}&key={api_key}"
    )
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read())
    upload_playlist = data["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

    url = (
        "https://www.googleapis.com/youtube/v3/playlistItems"
        f"?part=contentDetails&playlistId={upload_playlist}"
        f"&maxResults={max_results}&key={api_key}"
    )
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read())
    video_ids = [item["contentDetails"]["videoId"] for item in data.get("items", [])]
    if not video_ids:
        return []

    ids_param = ",".join(video_ids)
    url = (
        "https://www.googleapis.com/youtube/v3/videos"
        f"?part=snippet,statistics&id={ids_param}&key={api_key}"
    )
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read())

    results = []
    for item in data.get("items", []):
        stats = item.get("statistics", {})
        snippet = item["snippet"]
        results.append({
            "platform": "youtube",
            "post_id": item["id"],
            "title": snippet["title"],
            "post_type": "video",
            "published_at": snippet["publishedAt"],
            "views": int(stats.get("viewCount", 0) or 0),
            "likes": int(stats.get("likeCount", 0) or 0),
            "comments": int(stats.get("commentCount", 0) or 0),
            "url": f"https://youtube.com/watch?v={item['id']}",
        })
    return results


def fetch_ig_account(token: str, user_id: str) -> dict:
    params = urllib.parse.urlencode({
        "fields": "followers_count,media_count",
        "access_token": token,
    })
    url = f"https://graph.instagram.com/{user_id}?{params}"
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read())
    return {
        "followers": data.get("followers_count", 0),
        "video_count": data.get("media_count", 0),
    }


def fetch_ig_recent_media(token: str, user_id: str, limit: int = 20) -> list[dict]:
    params = urllib.parse.urlencode({
        "fields": "id,caption,media_type,timestamp,like_count,comments_count,permalink",
        "limit": limit,
        "access_token": token,
    })
    url = f"https://graph.instagram.com/{user_id}/media?{params}"
    with urllib.request.urlopen(url) as resp:
        data = json.loads(resp.read())

    results = []
    for item in data.get("data", []):
        results.append({
            "platform": "instagram",
            "post_id": item["id"],
            "title": (item.get("caption") or "")[:200],
            "post_type": item.get("media_type", ""),
            "published_at": item.get("timestamp", ""),
            "likes": item.get("like_count", 0),
            "comments": item.get("comments_count", 0),
            "url": item.get("permalink", ""),
        })
    return results


def save_channel_stats(conn: sqlite3.Connection, platform: str, stats: dict) -> None:
    conn.execute(
        """INSERT INTO channel_stats (fetched_at, platform, subscribers, total_views, video_count, followers)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            datetime.utcnow().isoformat(),
            platform,
            stats.get("subscribers", 0),
            stats.get("total_views", 0),
            stats.get("video_count", 0),
            stats.get("followers", 0),
        ),
    )
    conn.commit()


def save_posts(conn: sqlite3.Connection, posts: list[dict]) -> None:
    now = datetime.utcnow().isoformat()
    for p in posts:
        conn.execute(
            """INSERT INTO my_posts
               (fetched_at, platform, post_id, title, post_type, published_at,
                views, likes, comments, shares, reach, url)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                now, p.get("platform", ""), p.get("post_id", ""), p.get("title", ""),
                p.get("post_type", ""), p.get("published_at", ""), p.get("views", 0),
                p.get("likes", 0), p.get("comments", 0), p.get("shares", 0),
                p.get("reach", 0), p.get("url", ""),
            ),
        )
    conn.commit()


def print_top_posts(conn: sqlite3.Connection, limit: int = 5) -> None:
    rows = conn.execute(
        """SELECT platform, title, views + likes + comments AS total, published_at, url
           FROM my_posts ORDER BY total DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    print(f"\n{'─' * 70}\n  TOP {limit} POSTS BY ENGAGEMENT\n{'─' * 70}")
    for i, r in enumerate(rows, 1):
        print(f"  {i}. [{r[0].upper()}] {r[1][:50]}")
        print(f"     Engagement: {r[2]:,}  |  {r[3][:10]}  |  {r[4]}")
    print(f"{'─' * 70}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Analytics Tracker — your own channel stats")
    parser.add_argument("--youtube-key", default=os.environ.get("YOUTUBE_API_KEY"))
    parser.add_argument("--channel-id", default=os.environ.get("YOUTUBE_CHANNEL_ID"))
    parser.add_argument("--ig-token", default=os.environ.get("IG_ACCESS_TOKEN"))
    parser.add_argument("--ig-user-id", default=os.environ.get("IG_USER_ID"))
    parser.add_argument("--db", default="trending_signals.db")
    args = parser.parse_args()

    conn = init_db(args.db)

    if args.youtube_key and args.channel_id:
        print("[youtube] Fetching channel stats...")
        ch = fetch_youtube_channel(args.youtube_key, args.channel_id)
        save_channel_stats(conn, "youtube", ch)
        print(f"          Subscribers: {ch['subscribers']:,}  |  Views: {ch['total_views']:,}")
        posts = fetch_youtube_recent_videos(args.youtube_key, args.channel_id)
        save_posts(conn, posts)
        print(f"          → {len(posts)} videos saved")
    else:
        print("[youtube] Skipped — set YOUTUBE_API_KEY + YOUTUBE_CHANNEL_ID")

    if args.ig_token and args.ig_user_id:
        print("[instagram] Fetching account stats...")
        acct = fetch_ig_account(args.ig_token, args.ig_user_id)
        save_channel_stats(conn, "instagram", acct)
        print(f"            Followers: {acct['followers']:,}")
        posts = fetch_ig_recent_media(args.ig_token, args.ig_user_id)
        save_posts(conn, posts)
        print(f"            → {len(posts)} posts saved")
    else:
        print("[instagram] Skipped — set IG_ACCESS_TOKEN + IG_USER_ID")

    print_top_posts(conn)
    print(f"[done] Analytics saved to {args.db}")


if __name__ == "__main__":
    main()
