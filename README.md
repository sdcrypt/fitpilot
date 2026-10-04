# FitPilot

> Social media intelligence agents for health / fitness / nutrition / motivation creators.
> Scrapes what is trending, generates content briefs, tracks your analytics — all free, all local.

Built for creators who show up as themselves. Real photos. Real journey. No AI avatars.

---

## How It Works

Every morning at 06:00, three agents run in sequence on your Ubuntu laptop:

| Agent | Does | Output |
|---|---|---|
| **Trend Scout** | Scrapes YouTube, Google Trends, Reddit, Instagram | `trending_signals.db` |
| **Content Brief** | Reads top signals → Ollama (llama3.2:3b) → briefs | `content_briefs.json` |
| **Analytics** | Pulls your own YT + IG stats | `trending_signals.db` |

You wake up to a ready-made content plan. Zero cloud API costs.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│  DATA SOURCES                                                │
│  YouTube API v3 · Google Trends · Reddit API · Instaloader  │
└──────────┬───────────────┬──────────────┬────────────────────┘
           │               │              │
           ▼               ▼              ▼
┌──────────────────────────────────────────────────────────────┐
│  UBUNTU LAPTOP (always-on, i5 + 8GB RAM)                     │
│                                                              │
│  ① trend_scout.py ──────────────────► trending_signals.db   │
│                                                              │
│  ② content_brief.py ◄── DB                                  │
│                      ──► Ollama llama3.2:3b (:11434)         │
│                      ──► content_briefs.json                 │
│                                                              │
│  ③ analytics_tracker.py ───────────► trending_signals.db    │
└──────────────────────────────────────────────────────────────┘
```

---

## Tech Stack — $0/month

| Component | Tool |
|---|---|
| IG hashtag scraping | Instaloader (no login needed) |
| Google trend data | pytrends |
| Reddit hot posts | PRAW |
| YouTube trending | YouTube Data API v3 |
| LLM content briefs | Ollama + llama3.2:3b (CPU, local) |
| Storage | SQLite |
| Your analytics | YouTube + IG Graph API |
| Scheduling | Linux cron |

---

## Project Structure

```
fitpilot/
├── AGENTS.md                              ← agent guidelines
├── .gitignore
├── agents/
│   ├── commands/content-scout.md          ← /content-scout command
│   └── skills/
│       ├── content-scout/SKILL.md
│       ├── content-brief/SKILL.md
│       └── analytics-tracker/SKILL.md
└── tools/social/
    ├── .env.example                       ← copy to .env, fill in keys
    ├── requirements.txt
    ├── trend_scout.py                     ← Agent 1
    ├── content_brief.py                   ← Agent 2
    ├── analytics_tracker.py               ← Agent 3
    └── daily_run.sh                       ← cron entry point
```

---

## Setup (Ubuntu Laptop)

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/fitpilot.git
cd fitpilot/tools/social

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure credentials

```bash
cp .env.example .env
nano .env
```

| Key | Where to get it | Required for |
|---|---|---|
| `YOUTUBE_API_KEY` | Google Cloud Console → YouTube Data API v3 | YouTube trending + analytics |
| `YOUTUBE_CHANNEL_ID` | Your channel URL → About → Share | Your YT analytics |
| `REDDIT_CLIENT_ID` | reddit.com/prefs/apps → create "script" app | Reddit trending |
| `REDDIT_CLIENT_SECRET` | Same as above | Reddit trending |
| `IG_ACCESS_TOKEN` | developers.facebook.com/tools/explorer | Your IG analytics |
| `IG_USER_ID` | Same as above | Your IG analytics |

> Google Trends and Instagram hashtag scraping work with **no API key at all**.

### 3. Install Ollama + model

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.2:3b
ollama serve
```

### 4. Test it

```bash
# Quick test — no API keys needed
python trend_scout.py --skip-ig

# Generate your first briefs
python content_brief.py
```

### 5. Schedule daily runs

```bash
chmod +x daily_run.sh
crontab -e
# Add:
0 6 * * * /full/path/to/fitpilot/tools/social/daily_run.sh >> /var/log/fitpilot.log 2>&1
```

---

## Content Philosophy

> The brief is a starting point, not a script.

- The **YOUR ANGLE** section in each brief is the most important part — that is what makes your content different from every other fitness page.
- Always pair with a real photo of yourself: your workout, your meal, your moment.
- Trends give you the topic. You give it the truth.

---

## Roadmap

- [ ] Hashtag performance tracker
- [ ] Competitor analysis (top accounts in your niche)
- [ ] Best-time-to-post predictor from your own analytics history
- [ ] Full Reel voiceover script generator
- [ ] Weekly email digest

---

## License

MIT
