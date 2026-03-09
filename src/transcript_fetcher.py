import os
import re
import subprocess
import tempfile
import requests
from bs4 import BeautifulSoup


class TranscriptFetcher:
    def __init__(self, config: dict):
        self.config = config
        self.timeout = config["processing"].get("request_timeout_seconds", 30)
        self.max_chars = config["processing"].get("max_transcript_chars", 200000)

    def fetch(self, episode: dict) -> str | None:
        strategy = episode.get("transcript_strategy", "youtube")

        if strategy == "website":
            transcript = self._fetch_from_website(episode)
            if transcript:
                return self._truncate(transcript)
            # Fallback to YouTube if website fails
            print("    Website transcript not found, trying YouTube...")

        transcript = self._fetch_from_youtube(episode)
        if transcript:
            return self._truncate(transcript)

        return None

    # -------------------------------------------------------------------------
    # Website scraping
    # -------------------------------------------------------------------------

    def _fetch_from_website(self, episode: dict) -> str | None:
        url = episode.get("link", "")
        if not url:
            return None

        try:
            headers = {"User-Agent": "Mozilla/5.0 PodcastIntelligence/1.0"}
            resp = requests.get(url, headers=headers, timeout=self.timeout)
            resp.raise_for_status()
            return self._extract_text_from_html(resp.text, episode.get("transcript_css_selector", "article"))
        except Exception as e:
            print(f"    Website fetch error: {e}")
            return None

    def _extract_text_from_html(self, html: str, css_selector: str) -> str | None:
        soup = BeautifulSoup(html, "html.parser")

        # Try the configured selector first
        for selector in css_selector.split(","):
            el = soup.select_one(selector.strip())
            if el:
                text = el.get_text(separator=" ", strip=True)
                if len(text) > 500:  # Probably a real transcript
                    return text

        # Fallback: look for any large text block
        for tag in ["article", "main", ".content", ".post-content", ".entry-content"]:
            el = soup.select_one(tag)
            if el:
                text = el.get_text(separator=" ", strip=True)
                if len(text) > 500:
                    return text

        return None

    # -------------------------------------------------------------------------
    # YouTube captions via yt-dlp
    # -------------------------------------------------------------------------

    def _fetch_from_youtube(self, episode: dict) -> str | None:
        if not self._yt_dlp_available():
            print("    yt-dlp not installed — skipping YouTube transcript.")
            return None

        channel = episode.get("youtube_channel", "")
        title = episode["title"]

        # Build search query: prefer channel-scoped search, fall back to general
        search_query = f"ytsearch3:{episode['podcast_name']} {title}"

        with tempfile.TemporaryDirectory() as tmpdir:
            vtt_text = self._run_yt_dlp(search_query, tmpdir)
            if vtt_text:
                return vtt_text

            # Try a simpler query if the exact title didn't work
            short_title = " ".join(title.split()[:8])
            search_query2 = f"ytsearch3:{episode['podcast_name']} {short_title}"
            if search_query2 != search_query:
                vtt_text = self._run_yt_dlp(search_query2, tmpdir)
                if vtt_text:
                    return vtt_text

        return None

    def _run_yt_dlp(self, search_query: str, tmpdir: str) -> str | None:
        cmd = [
            "yt-dlp",
            "--write-auto-sub",
            "--write-sub",
            "--sub-lang", "en",
            "--sub-format", "vtt",
            "--skip-download",
            "--no-playlist",
            "--quiet",
            "--no-warnings",
            "-o", os.path.join(tmpdir, "%(id)s.%(ext)s"),
            search_query,
        ]

        try:
            subprocess.run(cmd, timeout=120, check=False, capture_output=True)
        except subprocess.TimeoutExpired:
            print("    yt-dlp timed out.")
            return None
        except Exception as e:
            print(f"    yt-dlp error: {e}")
            return None

        # Find and parse the first VTT file produced
        for fname in sorted(os.listdir(tmpdir)):
            if fname.endswith(".vtt"):
                with open(os.path.join(tmpdir, fname), encoding="utf-8", errors="replace") as f:
                    text = self._parse_vtt(f.read())
                if len(text.split()) > 200:  # Sanity check
                    return text

        return None

    def _parse_vtt(self, vtt: str) -> str:
        lines = vtt.split("\n")
        parts = []
        seen = set()

        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line.startswith("WEBVTT") or line.startswith("NOTE") or line.startswith("Kind:") or line.startswith("Language:"):
                continue
            if re.match(r"^\d+$", line):  # Sequence numbers
                continue
            if "-->" in line:  # Timestamps
                continue
            # Strip inline tags like <00:00:00.000><c>text</c>
            clean = re.sub(r"<[^>]+>", "", line).strip()
            if clean and clean not in seen:
                parts.append(clean)
                seen.add(clean)

        return " ".join(parts)

    def _truncate(self, text: str) -> str:
        if len(text) > self.max_chars:
            return text[: self.max_chars] + "\n\n[TRANSCRIPT TRUNCATED]"
        return text

    def _yt_dlp_available(self) -> bool:
        try:
            subprocess.run(["yt-dlp", "--version"], capture_output=True, timeout=5)
            return True
        except Exception:
            return False
