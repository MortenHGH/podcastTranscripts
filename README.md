# Podcast Intelligence System

Monitors 9 top health/fitness/longevity podcasts, extracts actionable advice using Google Gemini (free tier), and sends push notifications via ntfy.sh when new content is processed.

## Podcasts Monitored

| Podcast | Host | Transcript Source |
|---------|------|-------------------|
| Huberman Lab | Andrew Huberman | YouTube captions |
| The Drive | Peter Attia | YouTube captions |
| FoundMyFitness | Rhonda Patrick | Website (free transcripts) |
| Bryan Johnson Podcast | Bryan Johnson | YouTube captions |
| Dr. Layne Norton Podcast | Layne Norton | YouTube captions |
| RP Strength Podcast | Dr. Mike Israetel | YouTube captions |
| Mind Pump | Sal, Adam, Justin | YouTube captions |
| Boundless Life | Ben Greenfield | Website (free transcripts) |
| The Human Upgrade | Dave Asprey | YouTube captions |

## Output Structure

```
output/
├── MASTER_SUMMARY.md          ← Start here. All interventions in one place.
└── episodes/
    ├── huberman_lab/
    │   └── 2024-01-15_sleep-and-hormones.md
    ├── peter_attia/
    └── ...
```

Each episode file contains every actionable intervention with: what to do, why, downsides, time commitment, cost, and implementation notes — formatted for LLM ingestion.

`MASTER_SUMMARY.md` aggregates everything into a filterable table sorted by category and priority.

## Quick Start (Raspberry Pi)

```bash
git clone <this-repo>
cd lifeOptimizationAdvice
bash setup_pi.sh

# Edit your API key (free at aistudio.google.com/app/apikey)
nano .env   # Add: GEMINI_API_KEY=AIza-...

# Edit your ntfy topic (make it private/unique)
nano config.yaml  # Change ntfy.topic

# Test run
source .env && source venv/bin/activate
python main.py run --dry-run      # See what's new without spending API credits
python main.py run --limit 1      # Process 1 episode as a test
```

## Commands

```bash
# Check feeds and process all new episodes
python main.py run

# Preview what's new without processing
python main.py run --dry-run

# Process only N episodes (good for testing/cost control)
python main.py run --limit 2

# Force reprocess episodes you've already seen
python main.py run --force

# Analyze a transcript file you already have
python main.py analyze-file transcript.txt --podcast "Huberman Lab" --title "Sleep Episode"

# Rebuild the master summary from existing episode files
python main.py update-summary
```

## Cost

**Free.** Uses `gemini-1.5-flash` via Google AI Studio free tier:
- 1,000,000 tokens/day
- 15 requests/minute

A 2-hour podcast transcript is ~25,000 words (~33k tokens). You could process ~30 episodes/day before hitting the free limit. Weekly runs across all 9 podcasts will use a small fraction of the daily allowance.

Get your free API key at [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) — no billing required.

## Notifications

Install [ntfy](https://ntfy.sh) on your phone and subscribe to your topic (`ntfy.sh/<your-topic>`). You'll get a push notification whenever new episodes are analyzed, listing the interventions found.

Make your topic name hard to guess (e.g., `my-podcast-intel-x7k2`) to keep it private.
