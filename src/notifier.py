import requests


class Notifier:
    def __init__(self, config: dict):
        self.server = config["ntfy"]["server"].rstrip("/")
        self.topic = config["ntfy"]["topic"]

    def notify_new_episodes(self, processed: list[dict]):
        if not processed:
            return

        count = len(processed)
        total_interventions = sum(p["count"] for p in processed)

        title = f"🎙️ {count} new podcast episode{'s' if count > 1 else ''} analyzed"
        lines = [f"{total_interventions} new interventions extracted:\n"]

        for p in processed[:5]:  # Cap at 5 in notification
            ep = p["episode"]
            lines.append(f"• [{ep['podcast_name']}] {ep['title'][:50]}… ({p['count']} tips)")

        if len(processed) > 5:
            lines.append(f"• … and {len(processed) - 5} more")

        body = "\n".join(lines)
        self._send(title, body, priority="default")

    def notify_error(self, message: str):
        self._send("⚠️ Podcast Intelligence Error", message, priority="high")

    def _send(self, title: str, message: str, priority: str = "default"):
        url = f"{self.server}/{self.topic}"
        try:
            resp = requests.post(
                url,
                data=message.encode("utf-8"),
                headers={
                    "Title": title,
                    "Priority": priority,
                    "Tags": "brain",
                },
                timeout=10,
            )
            if resp.status_code == 200:
                print(f"  Notification sent to ntfy.sh/{self.topic}")
            else:
                print(f"  ntfy.sh returned {resp.status_code}: {resp.text[:100]}")
        except Exception as e:
            print(f"  Notification failed: {e}")
