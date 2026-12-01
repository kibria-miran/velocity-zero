"""Entity dataclasses for VELOCITY // ZERO."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class PlayerShip:
    """Player fighter state."""

    x: float
    y: float
    hp: int = 4
    max_hp: int = 4
    shield: int = 1
    weapon_level: int = 1  # 1..3
    bombs: int = 2
    auto_fire: bool = True
    fire_cooldown: float = 0.0
    invuln_timer: float = 0.0
    dash_cooldown: float = 0.0
    chrono_timer: float = 0.0  # Slows enemy bullets/movement when > 0
    overdrive: int = 0         # 0..100 built via kills and near-miss grazes
    multiplier: int = 1
    combo_timer: float = 0.0


@dataclass
class Bullet:
    """Projectile fired by player or enemy."""

    x: float
    y: float
    vx: float
    vy: float
    from_player: bool
    damage: int = 1
    grazed: bool = False
    kind: str = "normal"  # "normal", "diag_l", "diag_r", "fast"


@dataclass
class EnemyShip:
    """Hostile craft or dreadnought boss."""

    id: int
    kind: str  # "interceptor", "weaver", "bomber", "laser_drone", "boss"
    x: float
    y: float
    vx: float
    vy: float
    hp: int
    max_hp: int
    fire_timer: float
    score_value: int
    width: int = 1
    phase: float = 0.0
    laser_state: str = "idle"  # "idle", "warning", "firing"
    laser_timer: float = 0.0
    hit_flash: float = 0.0


@dataclass
class Powerup:
    """Falling upgrade pickup."""

    x: float
    y: float
    vy: float
    kind: str  # "W" (weapon), "S" (shield), "T" (chrono), "B" (bomb), "H" (hull)


@dataclass
class Particle:
    """Short-lived visual spark for explosions and dashes."""

    x: float
    y: float
    vx: float
    vy: float
    life: float
    char: str
    color_pair: int


@dataclass
class Star:
    """Background parallax star."""

    x: int
    y: float
    speed: float
    bright: bool


@dataclass
class FloatingText:
    """Short status popup such as GRAZE! or WAVE 3."""

    x: int
    y: float
    text: str
    life: float
    color_pair: int
    vy: float = -2.5
