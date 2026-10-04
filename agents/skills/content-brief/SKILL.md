---
name: content-brief
description: >
  Generate Instagram Reel and YouTube Short content briefs from trending signals
  using Ollama (llama3.2:3b running locally — fully free, no cloud API).
  Trigger: "generate briefs", "create content plan", "what should I post today".
allowed-tools: Read, Bash, Write
---

## Overview

Reads the top trending signals from `trending_signals.db` and generates
personalised content briefs (hook, angle, script, caption, hashtags, posting time)
via a local Llama 3.2 model running on Ollama.

## Prerequisites

- Trend scout has run at least once (signals in the DB)
- Ollama is running: `ollama serve`
- Model pulled: `ollama pull llama3.2:3b`

## Running

```bash
cd tools/social
source .venv/bin/activate

python content_brief.py                                # top 5, last 24h
python content_brief.py --top 10 --hours 48           # wider window
python content_brief.py --ollama http://192.168.1.x:11434  # remote Ollama
```

## Each Brief Contains

| Field | Description |
|---|---|
| HOOK | First 3 seconds — stops the scroll |
| YOUR ANGLE | How you connect this trend to your personal story |
| SCRIPT OUTLINE | 5 bullet points for a 30-60 second video |
| CAPTION | Max 150 chars + call to action |
| HASHTAGS | 10 tags: broad + niche mix |
| BEST POSTING TIME | Day + time + reasoning |

## Important Rules

- Briefs are starting points — always add your own real photos and personal story.
- The "YOUR ANGLE" section is what makes your content authentic.
- Never claim results you haven't personally achieved.
