#!/usr/bin/env python3
"""
Podcast Intelligence System
Monitors health/fitness/longevity podcasts, extracts actionable advice via Gemini.

Usage:
  python main.py run                    # Check for new episodes and process them
  python main.py run --dry-run          # See what's new without processing
  python main.py run --limit 2          # Process only 2 episodes (good for testing)
  python main.py run --force            # Reprocess already-seen episodes
  python main.py analyze-file FILE      # Analyze a local transcript file
  python main.py update-summary         # Rebuild MASTER_SUMMARY from existing episode files
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.config import load_config
from src.state_manager import StateManager
from src.feed_monitor import FeedMonitor
from src.transcript_fetcher import TranscriptFetcher
from src.analyzer import Analyzer
from src.output_writer import OutputWriter
from src.notifier import Notifier


def run_pipeline(config: dict, dry_run: bool = False, force: bool = False, limit: int | None = None):
    state = StateManager(config["output"]["data_dir"])
    monitor = FeedMonitor(config)
    fetcher = TranscriptFetcher(config)
    analyzer = Analyzer(config)
    writer = OutputWriter(config)
    notifier = Notifier(config)

    print("=" * 60)
    print("Checking RSS feeds for new episodes...")
    print("=" * 60)

    new_episodes = monitor.get_new_episodes(state, force=force)

    if not new_episodes:
        print("\nNo new episodes found. All feeds are up to date.")
        return

    print(f"\nFound {len(new_episodes)} new episode(s).")

    if dry_run:
        print("\n[DRY RUN] Episodes that would be processed:")
        for ep in new_episodes:
            print(f"  • [{ep['podcast_name']}] {ep['title'][:70]}")
        return

    if limit:
        new_episodes = new_episodes[:limit]
        print(f"Processing {limit} episode(s) (--limit flag applied).")

    processed = []
    failed = []

    for ep in new_episodes:
        print(f"\n{'─' * 60}")
        print(f"[{ep['podcast_name']}]")
        print(f"{ep['title'][:80]}")
        print(f"Date: {ep['date']} | Strategy: {ep['transcript_strategy']}")
        print(f"{'─' * 60}")

        print("  Fetching transcript...")
        transcript = fetcher.fetch(ep)

        if not transcript:
            print("  SKIP: No transcript available.")
            failed.append(ep)
            continue

        word_count = len(transcript.split())
        print(f"  Transcript: {word_count:,} words. Sending to Gemini...")

        analysis = analyzer.analyze(ep, transcript)

        if not analysis:
            print("  ERROR: Analysis failed.")
            failed.append(ep)
            continue

        n = len(analysis.get("interventions", []))
        print(f"  Extracted {n} intervention(s).")

        ep_file = writer.write_episode(ep, analysis)
        state.mark_processed(ep)
        processed.append({"episode": ep, "file": ep_file, "count": n})

        print(f"  Saved: {ep_file}")

    if processed:
        print(f"\n{'=' * 60}")
        print("Updating master summary...")
        writer.update_master_summary()
        print(f"  Saved: {config['output']['master_summary']}")

        notifier.notify_new_episodes(processed)

    print(f"\nDone. Processed: {len(processed)}  |  Skipped (no transcript): {len(failed)}")


def analyze_file(config: dict, transcript_path: str, podcast: str, title: str, date: str | None):
    analyzer = Analyzer(config)
    writer = OutputWriter(config)

    with open(transcript_path, encoding="utf-8", errors="replace") as f:
        transcript = f.read()

    episode = {
        "id": f"manual_{podcast}_{title}",
        "title": title,
        "date": date or "2024-01-01",
        "link": transcript_path,
        "podcast_name": podcast,
        "podcast_slug": podcast.lower().replace(" ", "_"),
        "transcript_strategy": "manual",
    }

    print(f"Analyzing: {title}")
    print(f"Transcript: {len(transcript.split()):,} words")

    analysis = analyzer.analyze(episode, transcript)
    if not analysis:
        print("Analysis failed.")
        sys.exit(1)

    n = len(analysis.get("interventions", []))
    ep_file = writer.write_episode(episode, analysis)
    writer.update_master_summary()

    print(f"Done. {n} interventions extracted.")
    print(f"Saved: {ep_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Podcast Intelligence System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command")

    # run
    run_p = sub.add_parser("run", help="Check for new episodes and process them")
    run_p.add_argument("--dry-run", action="store_true", help="List new episodes without processing")
    run_p.add_argument("--force", action="store_true", help="Reprocess already-seen episodes")
    run_p.add_argument("--limit", type=int, metavar="N", help="Process at most N episodes")

    # analyze-file
    af_p = sub.add_parser("analyze-file", help="Analyze a local transcript file")
    af_p.add_argument("file", help="Path to transcript (.txt, .vtt, etc.)")
    af_p.add_argument("--podcast", required=True, help="Podcast name")
    af_p.add_argument("--title", required=True, help="Episode title")
    af_p.add_argument("--date", help="Episode date YYYY-MM-DD")

    # update-summary
    sub.add_parser("update-summary", help="Regenerate MASTER_SUMMARY from existing episode files")

    args = parser.parse_args()

    # Load config
    config_path = Path(__file__).parent / "config.yaml"
    if not config_path.exists():
        print(f"ERROR: config.yaml not found at {config_path}")
        sys.exit(1)

    config = load_config(config_path)

    # Resolve API key from environment (preferred) or config
    api_key = os.environ.get("GEMINI_API_KEY") or config.get("gemini", {}).get("api_key", "")
    if not api_key or api_key.startswith("${"):
        print("ERROR: GEMINI_API_KEY environment variable is not set.")
        print("  Get a free key at: https://aistudio.google.com/app/apikey")
        print("  Export it with:    export GEMINI_API_KEY=AIza-...")
        sys.exit(1)

    config["gemini"]["api_key"] = api_key

    # Dispatch
    if args.command == "run" or args.command is None:
        dry_run = getattr(args, "dry_run", False)
        force = getattr(args, "force", False)
        limit = getattr(args, "limit", None)
        run_pipeline(config, dry_run=dry_run, force=force, limit=limit)

    elif args.command == "analyze-file":
        analyze_file(config, args.file, args.podcast, args.title, getattr(args, "date", None))

    elif args.command == "update-summary":
        writer = OutputWriter(config)
        writer.update_master_summary()
        print(f"Master summary updated: {config['output']['master_summary']}")


if __name__ == "__main__":
    main()
