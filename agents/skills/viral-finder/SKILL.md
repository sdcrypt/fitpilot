---
name: viral-finder
description: >
  Surface real trending posts, videos, and threads with direct clickable links
  so the creator can watch/read them before making their own content.
  Trigger: "show me what's viral", "what's trending today", "give me examples",
  "show me real posts", "what should I watch for inspiration".
allowed-tools: Read, Bash, Write
---

## Overview

Reads today's top signals from the DB and generates `viral_report.md` — a
human-readable file with direct links to the actual content that is blowing up.

For Reddit it also fetches the top comments so you can see exactly what the
audience is reacting to. That is the real insight — not just the topic,
but what people are *saying* about it.

## Running

```bash
cd tools/social
source .venv/bin/activate

python viral_finder.py                  # top 5 per platform, last 24h
python viral_finder.py --top 8          # more examples
python viral_finder.py --no-reddit-comments  # faster, skip comment fetch
```

## Output — viral_report.md

Grouped by platform, each entry has:
- Direct link to the real post/video
- Engagement numbers (views, likes, comments)
- For Reddit: top 3 comments showing WHY it resonated
- For Instagram: caption + hashtags used
- For Google Trends: rising search queries people are actively typing

## How to Use It

1. Open `viral_report.md` every morning
2. Click the YouTube links — watch the first 10 seconds of the top videos (that's the hook)
3. Read the Reddit thread comments — those are content ideas in themselves
4. Check the Instagram posts — note the caption style, the hashtag mix
5. Then open `content_briefs.json` — your AI-generated plan for what to make today

The viral report answers: "What is working RIGHT NOW?"
The content brief answers: "Here is YOUR version of that."
