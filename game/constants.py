"""Game constants, difficulty profiles, color IDs, and glyph helpers."""

from dataclasses import dataclass
from typing import Dict, Tuple

# Logical playfield dimensions (characters)
ARENA_WIDTH = 56
ARENA_HEIGHT = 28

# Simulation step rate (30 ticks/sec for crisp, consistent terminal refresh)
TICK_DT = 1.0 / 30.0

MIN_TERM_WIDTH = 82
MIN_TERM_HEIGHT = 30

# Color pair IDs
CP_DEFAULT = 1
CP_PLAYER = 2
CP_PLAYER_SHIELD = 3
CP_BULLET_PLAYER = 4
CP_BULLET_ENEMY = 5
CP_ENEMY_LIGHT = 6
CP_ENEMY_HEAVY = 7
CP_ENEMY_LASER = 8
CP_BOSS = 9
CP_WARN = 10
CP_BEAM = 11
CP_POWERUP_W = 12
CP_POWERUP_S = 13
CP_POWERUP_T = 14
CP_POWERUP_B = 15
CP_STAR_DIM = 16
CP_STAR_BRIGHT = 17
CP_HUD = 18
CP_EXPLOSION = 19
CP_CHRONO = 20


@dataclass(frozen=True)
class DifficultyConfig:
    """Tuning parameters for each arcade difficulty mode."""

    name: str
    spawn_rate_mult: float
    bullet_speed_mult: float
    enemy_hp_mult: float
    score_mult: float


DIFFICULTIES: Tuple[DifficultyConfig, ...] = (
    DifficultyConfig("CHILL", 0.78, 0.82, 0.85, 0.8),
    DifficultyConfig("ARCADE", 1.0, 1.0, 1.0, 1.0),
    DifficultyConfig("HYPER", 1.32, 1.25, 1.2, 1.5),
)

GLYPHS: Dict[str, Tuple[str, str]] = {
    "player": ("◄▲►", "<^>"),
    "interceptor": ("V", "V"),
    "weaver": ("W", "W"),
    "bomber": ("[M]", "[M]"),
    "laser_drone": ("=X=", "=X="),
    "boss": ("◄═[CORE]═►", "<=[CORE]=>"),
    "p_bullet": ("│", "|"),
    "p_bullet_diag_l": ("╱", "/"),
    "p_bullet_diag_r": ("╲", "\\"),
    "e_bullet": ("●", "o"),
    "e_bullet_fast": ("♦", "*"),
    "warn_line": ("┆", ":"),
    "beam_line": ("┃", "|"),
}


def get_glyph(key: str, ascii_mode: bool = False) -> str:
    """Return Unicode or ASCII representation for a glyph key."""
    pair = GLYPHS.get(key, ("?", "?"))
    return pair[1] if ascii_mode else pair[0]
