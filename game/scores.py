"""Persistent local high-score storage for VELOCITY // ZERO."""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import List

DEFAULT_SCORE_PATH = Path.home() / ".velocity_zero_scores.json"
MAX_SCORES = 8


@dataclass
class ScoreEntry:
    """Single recorded arcade run."""

    score: int
    wave: int
    kills: int
    grazes: int
    difficulty: str


def load_scores(path: Path = DEFAULT_SCORE_PATH) -> List[ScoreEntry]:
    """Load saved high scores sorted descending by score."""
    try:
        if not path.exists():
            return []
        raw = json.loads(path.read_text(encoding="utf-8"))
        entries = [
            ScoreEntry(
                score=int(item.get("score", 0)),
                wave=int(item.get("wave", 1)),
                kills=int(item.get("kills", 0)),
                grazes=int(item.get("grazes", 0)),
                difficulty=str(item.get("difficulty", "ARCADE")),
            )
            for item in raw
            if isinstance(item, dict)
        ]
        entries.sort(key=lambda e: e.score, reverse=True)
        return entries[:MAX_SCORES]
    except (OSError, ValueError, TypeError):
        return []


def save_score(
    entry: ScoreEntry, path: Path = DEFAULT_SCORE_PATH
) -> List[ScoreEntry]:
    """Append a run entry, keep top scores, and persist to disk."""
    entries = load_scores(path)
    entries.append(entry)
    entries.sort(key=lambda e: e.score, reverse=True)
    entries = entries[:MAX_SCORES]
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps([asdict(e) for e in entries], indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass
    return entries
