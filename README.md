# Podcast Intelligence System

Monitors 9 top health/fitness/longevity podcasts, extracts actionable advice using Claude, and sends push notifications via ntfy.sh when new content is processed.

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

# Edit your API key
nano .env   # Add: ANTHROPIC_API_KEY=sk-ant-...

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

## Cost Estimate

Using `claude-sonnet-4-6` (~$3/1M input tokens):

- Average 2-hour podcast transcript ≈ 25,000 words ≈ ~33k tokens
- Cost per episode: ~$0.10–$0.15
- 9 podcasters × ~2 new episodes/week = ~18 episodes/week → ~$1.80–$2.70/week
- Running weekly: ~$7–11/month

To reduce cost: set `processing.max_transcript_chars` lower in `config.yaml`, or use `claude-haiku-4-5` model.

## Notifications

Install [ntfy](https://ntfy.sh) on your phone and subscribe to your topic (`ntfy.sh/<your-topic>`). You'll get a push notification whenever new episodes are analyzed, listing the interventions found.

Make your topic name hard to guess (e.g., `my-podcast-intel-x7k2`) to keep it private.
