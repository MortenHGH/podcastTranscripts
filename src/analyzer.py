import json
import re
import anthropic


SYSTEM_PROMPT = """You are an expert health, fitness, and longevity advisor analyzing podcast transcripts.
Your job is to extract every concrete, actionable intervention a person can implement in their life.
Be thorough, specific, and brutally honest about evidence quality and downsides.
Always return valid JSON and nothing else."""

USER_PROMPT_TEMPLATE = """Podcast: {podcast_name}
Episode: {episode_title}
Date: {episode_date}

TRANSCRIPT:
{transcript}

---

Extract EVERY actionable intervention mentioned in this transcript. Be exhaustive — include every supplement, protocol, habit, tool, or behavior change discussed. Only skip vague concepts with no concrete action.

Return ONLY this JSON structure (no markdown, no explanation):
{{
  "episode_summary": "2-3 sentence overview of the episode's main topics",
  "key_themes": ["theme1", "theme2", "theme3"],
  "interventions": [
    {{
      "title": "short action name (3-8 words)",
      "category": "sleep|exercise|nutrition|supplementation|recovery|cognitive|stress|environment|biomarkers|other",
      "priority": "high|medium|low",
      "action": "Exactly what to do — be specific: dosages, timing, frequency, duration",
      "why": "1-2 sentences on the mechanism or evidence base",
      "downsides": "Honest list of risks, side effects, contraindications, or limitations",
      "time_commitment": "e.g. 10 min/day, 1 hr/week, 5 min before bed",
      "cost": "Free | Low ($1-20/mo) | Moderate ($20-100/mo) | High ($100+/mo) | One-time: $X",
      "effort": "easy|medium|hard",
      "implementation_notes": "1-3 sentences on how to actually start or integrate this"
    }}
  ]
}}"""


class Analyzer:
    def __init__(self, config: dict):
        self.client = anthropic.Anthropic(api_key=config["anthropic"]["api_key"])
        self.model = config["anthropic"]["model"]
        self.max_tokens = config["anthropic"]["max_tokens"]

    def analyze(self, episode: dict, transcript: str) -> dict | None:
        prompt = USER_PROMPT_TEMPLATE.format(
            podcast_name=episode["podcast_name"],
            episode_title=episode["title"],
            episode_date=episode["date"],
            transcript=transcript,
        )

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            raw = response.content[0].text.strip()
            return self._parse_json(raw)

        except anthropic.APIError as e:
            print(f"    Claude API error: {e}")
            return None
        except Exception as e:
            print(f"    Unexpected analyzer error: {e}")
            return None

    def _parse_json(self, text: str) -> dict | None:
        # Strip markdown code fences if present
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
        text = re.sub(r"\s*```$", "", text, flags=re.MULTILINE)
        text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to find a JSON object in the text
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except Exception:
                    pass
            print("    ERROR: Could not parse JSON from Claude response.")
            return None
