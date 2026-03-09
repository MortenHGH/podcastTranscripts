import json
from pathlib import Path
from datetime import datetime


class StateManager:
    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.data_dir / "state.json"
        self._state = self._load()

    def _load(self) -> dict:
        if self.state_file.exists():
            with open(self.state_file) as f:
                return json.load(f)
        return {"processed_episodes": {}}

    def _save(self):
        with open(self.state_file, "w") as f:
            json.dump(self._state, f, indent=2)

    def is_processed(self, episode_id: str) -> bool:
        return episode_id in self._state["processed_episodes"]

    def mark_processed(self, episode: dict):
        self._state["processed_episodes"][episode["id"]] = {
            "title": episode["title"],
            "podcast": episode["podcast_name"],
            "processed_at": datetime.utcnow().isoformat(),
        }
        self._save()

    def get_all_processed(self) -> dict:
        return self._state["processed_episodes"]
