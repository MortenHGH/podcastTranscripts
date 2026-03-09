import feedparser
from datetime import datetime
from dateutil import parser as dateparser


class FeedMonitor:
    def __init__(self, config: dict):
        self.config = config
        self.feeds = config["feeds"]
        self.min_duration = config["processing"].get("min_episode_duration_minutes", 20)

    def get_new_episodes(self, state_manager, force: bool = False) -> list[dict]:
        new_episodes = []

        for feed_cfg in self.feeds:
            print(f"  Checking: {feed_cfg['name']}")
            episodes = self._fetch_feed(feed_cfg)
            for ep in episodes:
                if force or not state_manager.is_processed(ep["id"]):
                    new_episodes.append(ep)

        # Sort oldest first so we process in chronological order
        new_episodes.sort(key=lambda e: e["date"])
        return new_episodes

    def _fetch_feed(self, feed_cfg: dict) -> list[dict]:
        try:
            feed = feedparser.parse(
                feed_cfg["rss"],
                request_headers={"User-Agent": "Mozilla/5.0 PodcastIntelligence/1.0"},
            )
        except Exception as e:
            print(f"    ERROR fetching {feed_cfg['name']}: {e}")
            return []

        episodes = []
        for entry in feed.entries:
            ep = self._parse_entry(entry, feed_cfg)
            if ep:
                episodes.append(ep)

        return episodes

    def _parse_entry(self, entry, feed_cfg: dict) -> dict | None:
        try:
            title = entry.get("title", "").strip()
            link = entry.get("link", "")
            ep_id = entry.get("id") or entry.get("guid") or link

            # Parse date
            date_str = entry.get("published") or entry.get("updated", "")
            try:
                date = dateparser.parse(date_str)
            except Exception:
                date = datetime.utcnow()

            # Check duration if available (itunes:duration)
            duration_secs = self._get_duration_seconds(entry)
            if duration_secs and duration_secs < self.min_duration * 60:
                return None

            return {
                "id": ep_id,
                "title": title,
                "link": link,
                "date": date.strftime("%Y-%m-%d") if date else "unknown",
                "podcast_name": feed_cfg["name"],
                "podcast_slug": feed_cfg["slug"],
                "transcript_strategy": feed_cfg.get("transcript_strategy", "youtube"),
                "youtube_channel": feed_cfg.get("youtube_channel", ""),
                "transcript_css_selector": feed_cfg.get("transcript_css_selector", "article"),
                "transcript_base_url": feed_cfg.get("transcript_base_url", ""),
                "duration_secs": duration_secs,
                "summary": entry.get("summary", "")[:500],
            }
        except Exception as e:
            print(f"    Warning: could not parse entry: {e}")
            return None

    def _get_duration_seconds(self, entry) -> int | None:
        itunes = entry.get("itunes_duration")
        if not itunes:
            return None
        try:
            parts = str(itunes).split(":")
            if len(parts) == 3:
                h, m, s = parts
                return int(h) * 3600 + int(m) * 60 + int(s)
            elif len(parts) == 2:
                m, s = parts
                return int(m) * 60 + int(s)
            else:
                return int(parts[0])
        except Exception:
            return None
