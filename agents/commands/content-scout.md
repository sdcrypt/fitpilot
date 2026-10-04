# /content-scout

Run the full FitPilot pipeline: trend scout → content briefs → analytics.

## Usage

```
/content-scout              # full pipeline
/content-scout scout        # trend scout only
/content-scout brief        # content briefs only (scout must have run first)
/content-scout analytics    # your channel analytics only
```

## What Runs

1. **Trend Scout** — scrapes YouTube, Google Trends, Reddit, Instagram → `trending_signals.db`
2. **Content Brief Generator** — top 5 signals → Ollama → `content_briefs.json`
3. **Analytics Tracker** — your YouTube + IG stats → DB

## Output Shown to User

- Top 5 trending signals by engagement
- Generated brief for each (hook + caption + hashtags)
- Your best-performing post this week
