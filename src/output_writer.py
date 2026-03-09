import json
import re
from pathlib import Path
from datetime import datetime


CATEGORY_EMOJI = {
    "sleep": "💤",
    "exercise": "🏋️",
    "nutrition": "🥗",
    "supplementation": "💊",
    "recovery": "🔄",
    "cognitive": "🧠",
    "stress": "🧘",
    "environment": "🌿",
    "biomarkers": "🔬",
    "other": "📌",
}

PRIORITY_EMOJI = {"high": "🔴", "medium": "🟡", "low": "🟢"}


class OutputWriter:
    def __init__(self, config: dict):
        self.episodes_dir = Path(config["output"]["episodes_dir"])
        self.master_summary = Path(config["output"]["master_summary"])
        self.episodes_dir.mkdir(parents=True, exist_ok=True)
        self.master_summary.parent.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------------------------------
    # Episode file
    # -------------------------------------------------------------------------

    def write_episode(self, episode: dict, analysis: dict) -> Path:
        podcast_dir = self.episodes_dir / episode["podcast_slug"]
        podcast_dir.mkdir(parents=True, exist_ok=True)

        safe_title = re.sub(r"[^\w\s-]", "", episode["title"])[:60].strip()
        safe_title = re.sub(r"\s+", "-", safe_title).lower()
        base_name = f"{episode['date']}_{safe_title}"

        md_path = podcast_dir / f"{base_name}.md"
        json_path = podcast_dir / f"{base_name}.json"

        # Save raw analysis JSON for summary regeneration
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump({"episode": episode, "analysis": analysis}, f, indent=2)

        # Write markdown
        md = self._render_episode_md(episode, analysis)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md)

        return md_path

    def _render_episode_md(self, episode: dict, analysis: dict) -> str:
        interventions = analysis.get("interventions", [])
        themes = ", ".join(analysis.get("key_themes", []))
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

        lines = [
            f"---",
            f"podcast: {episode['podcast_name']}",
            f"episode: {episode['title']}",
            f"date: {episode['date']}",
            f"url: {episode.get('link', '')}",
            f"processed: {now}",
            f"intervention_count: {len(interventions)}",
            f"themes: {themes}",
            f"---",
            "",
            f"# {episode['title']}",
            "",
            f"**Podcast:** {episode['podcast_name']}  ",
            f"**Date:** {episode['date']}  ",
            f"**Source:** [{episode.get('link', 'N/A')}]({episode.get('link', '#')})",
            "",
            "## Episode Summary",
            "",
            analysis.get("episode_summary", "No summary available."),
            "",
            f"**Key themes:** {themes}",
            "",
            "---",
            "",
            f"## Actionable Interventions ({len(interventions)} total)",
            "",
            "> This section is formatted for direct LLM ingestion. Each intervention includes",
            "> everything needed to evaluate and implement it without re-reading the episode.",
            "",
        ]

        for i, iv in enumerate(interventions, 1):
            cat = iv.get("category", "other")
            pri = iv.get("priority", "medium")
            emoji = CATEGORY_EMOJI.get(cat, "📌")
            p_emoji = PRIORITY_EMOJI.get(pri, "🟡")

            lines += [
                f"### {emoji} {i}. {iv.get('title', 'Untitled')}",
                "",
                f"| Field | Details |",
                f"|-------|---------|",
                f"| **Category** | {cat.title()} |",
                f"| **Priority** | {p_emoji} {pri.title()} |",
                f"| **Effort** | {iv.get('effort', 'N/A').title()} |",
                f"| **Time Commitment** | {iv.get('time_commitment', 'N/A')} |",
                f"| **Cost** | {iv.get('cost', 'N/A')} |",
                "",
                f"**Action:** {iv.get('action', '')}",
                "",
                f"**Why:** {iv.get('why', '')}",
                "",
                f"**Downsides/Risks:** {iv.get('downsides', '')}",
                "",
                f"**How to implement:** {iv.get('implementation_notes', '')}",
                "",
                "---",
                "",
            ]

        return "\n".join(lines)

    # -------------------------------------------------------------------------
    # Master summary
    # -------------------------------------------------------------------------

    def update_master_summary(self):
        all_data = self._load_all_episode_data()
        if not all_data:
            return

        md = self._render_master_summary(all_data)
        with open(self.master_summary, "w", encoding="utf-8") as f:
            f.write(md)

    def _load_all_episode_data(self) -> list[dict]:
        results = []
        for json_file in sorted(self.episodes_dir.rglob("*.json")):
            try:
                with open(json_file, encoding="utf-8") as f:
                    data = json.load(f)
                    results.append(data)
            except Exception:
                continue
        return results

    def _render_master_summary(self, all_data: list[dict]) -> str:
        now = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

        # Flatten all interventions with episode metadata attached
        all_interventions = []
        for data in all_data:
            ep = data["episode"]
            for iv in data["analysis"].get("interventions", []):
                iv["_podcast"] = ep["podcast_name"]
                iv["_episode_title"] = ep["title"]
                iv["_episode_date"] = ep["date"]
                iv["_episode_url"] = ep.get("link", "")
                iv["_podcast_slug"] = ep["podcast_slug"]
                all_interventions.append(iv)

        # Group by category
        by_category: dict[str, list] = {}
        for iv in all_interventions:
            cat = iv.get("category", "other")
            by_category.setdefault(cat, []).append(iv)

        total = len(all_interventions)
        high_count = sum(1 for iv in all_interventions if iv.get("priority") == "high")
        free_count = sum(1 for iv in all_interventions if "free" in iv.get("cost", "").lower())
        episode_count = len(all_data)

        lines = [
            f"---",
            f"last_updated: {now}",
            f"total_episodes: {episode_count}",
            f"total_interventions: {total}",
            f"high_priority: {high_count}",
            f"free_interventions: {free_count}",
            f"---",
            "",
            "# Life Optimization Master Summary",
            "",
            "> **Purpose:** This file gives you (and your LLM assistant) a complete overview of every",
            "> actionable intervention extracted from your podcast library. Filter by category, priority,",
            "> cost, or time commitment to decide what to implement next.",
            "> Each row links back to the full episode file for deeper context.",
            "",
            "## Stats",
            "",
            f"| Metric | Count |",
            f"|--------|-------|",
            f"| Episodes analyzed | {episode_count} |",
            f"| Total interventions | {total} |",
            f"| High priority | {high_count} |",
            f"| Free interventions | {free_count} |",
            f"| Categories covered | {len(by_category)} |",
            "",
            "---",
            "",
            "## Interventions by Category",
            "",
        ]

        category_order = [
            "sleep", "exercise", "nutrition", "supplementation",
            "recovery", "cognitive", "stress", "environment", "biomarkers", "other"
        ]
        sorted_cats = sorted(
            by_category.keys(),
            key=lambda c: category_order.index(c) if c in category_order else 99
        )

        for cat in sorted_cats:
            ivs = by_category[cat]
            emoji = CATEGORY_EMOJI.get(cat, "📌")
            # Sort: high priority first, then medium, then low
            priority_order = {"high": 0, "medium": 1, "low": 2}
            ivs.sort(key=lambda x: priority_order.get(x.get("priority", "low"), 2))

            lines += [
                f"### {emoji} {cat.title()} ({len(ivs)})",
                "",
                "| Priority | Intervention | Why (brief) | Time | Cost | Source |",
                "|----------|-------------|-------------|------|------|--------|",
            ]

            for iv in ivs:
                pri = iv.get("priority", "medium")
                p_emoji = PRIORITY_EMOJI.get(pri, "🟡")
                why_short = iv.get("why", "")[:80].rstrip() + ("…" if len(iv.get("why", "")) > 80 else "")
                source = f"{iv['_podcast']}"
                ep_file = f"episodes/{iv['_podcast_slug']}/{iv['_episode_date']}_{_slugify(iv['_episode_title'])}.md"

                lines.append(
                    f"| {p_emoji} {pri.title()} | **{iv.get('title', '')}** | {why_short} | "
                    f"{iv.get('time_commitment', 'N/A')} | {iv.get('cost', 'N/A')} | "
                    f"[{source}]({ep_file}) |"
                )

            lines += ["", "---", ""]

        # Recently processed episodes
        lines += [
            "## Episodes Processed",
            "",
            "| Date | Podcast | Episode | Interventions |",
            "|------|---------|---------|---------------|",
        ]

        sorted_data = sorted(all_data, key=lambda d: d["episode"].get("date", ""), reverse=True)
        for data in sorted_data:
            ep = data["episode"]
            count = len(data["analysis"].get("interventions", []))
            ep_file = f"episodes/{ep['podcast_slug']}/{ep['date']}_{_slugify(ep['title'])}.md"
            lines.append(
                f"| {ep['date']} | {ep['podcast_name']} | [{ep['title'][:60]}]({ep_file}) | {count} |"
            )

        lines += [
            "",
            "---",
            "",
            "## LLM Usage Notes",
            "",
            "When using this file with your LLM life optimization setup:",
            "- Reference specific episodes by clicking the Source links above",
            "- Ask your LLM to cross-reference interventions with your current stack to avoid redundancy or conflicts",
            "- High-priority, free, and low-effort interventions are the best starting points",
            "- Supplementation interventions should be validated against your current bloodwork and goals",
            "",
        ]

        return "\n".join(lines)


def _slugify(text: str) -> str:
    safe = re.sub(r"[^\w\s-]", "", text)[:60].strip()
    return re.sub(r"\s+", "-", safe).lower()
