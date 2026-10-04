---
name: analytics-tracker
description: >
  Pull your own YouTube and Instagram channel stats to track what content
  actually performs for YOUR audience. Closes the feedback loop.
  Trigger: "check my analytics", "how is my channel doing", "what's working".
allowed-tools: Read, Bash, Write
---

## Overview

Fetches your own post metrics from YouTube Data API and Instagram Graph API,
saves them to `trending_signals.db`, and prints your top-performing posts.

## Running

```bash
cd tools/social
source .venv/bin/activate

python analytics_tracker.py    # reads credentials from .env
```

## What It Tracks

| Metric | YouTube | Instagram |
|---|---|---|
| Subscribers / Followers | ✓ | ✓ |
| Views per video | ✓ | — |
| Likes | ✓ | ✓ |
| Comments | ✓ | ✓ |
| Reach | — | ✓ |

## Setup

- **YouTube**: Set `YOUTUBE_API_KEY` + `YOUTUBE_CHANNEL_ID` in `.env`
- **Instagram**: Set `IG_ACCESS_TOKEN` + `IG_USER_ID` in `.env`
  - Requires Creator or Business account linked to a Facebook Page
  - Get token at: https://developers.facebook.com/tools/explorer
