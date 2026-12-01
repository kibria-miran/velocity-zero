"""Real-time simulation engine for VELOCITY // ZERO."""

from dataclasses import dataclass, field
import math
import random
from typing import List, Optional

from .constants import (
    ARENA_HEIGHT,
    ARENA_WIDTH,
    CP_BEAM,
    CP_BULLET_ENEMY,
    CP_CHRONO,
    CP_EXPLOSION,
    CP_HUD,
    CP_POWERUP_B,
    CP_POWERUP_S,
    CP_POWERUP_T,
    CP_POWERUP_W,
    CP_WARN,
    DIFFICULTIES,
    DifficultyConfig,
)
from .entities import (
    Bullet,
    EnemyShip,
    FloatingText,
    Particle,
    PlayerShip,
    Powerup,
    Star,
)


@dataclass
class ArcadeGame:
    """Complete mutable state of a real-time VELOCITY // ZERO run."""

    difficulty: DifficultyConfig = DIFFICULTIES[1]
    seed: int = 0
    rng: random.Random = field(default_factory=random.Random)
    width: int = ARENA_WIDTH
    height: int = ARENA_HEIGHT
    status: str = "playing"  # "playing", "paused", "gameover"
    elapsed: float = 0.0
    wave: int = 1
    wave_timer: float = 0.0
    spawn_timer: float = 0.8
    score: int = 0
    kills: int = 0
    grazes: int = 0
    best_combo: int = 1
    shake_timer: float = 0.0
    flash_timer: float = 0.0
    next_enemy_id: int = 1
    player: PlayerShip = field(
        default_factory=lambda: PlayerShip(x=ARENA_WIDTH // 2, y=ARENA_HEIGHT - 4)
    )
    bullets: List[Bullet] = field(default_factory=list)
    enemies: List[EnemyShip] = field(default_factory=list)
    powerups: List[Powerup] = field(default_factory=list)
    particles: List[Particle] = field(default_factory=list)
    popups: List[FloatingText] = field(default_factory=list)
    stars: List[Star] = field(default_factory=list)

    @classmethod
    def new_run(
        cls, difficulty_idx: int = 1, seed: Optional[int] = None
    ) -> "ArcadeGame":
        actual_seed = seed if seed is not None else random.randint(100000, 999999)
        diff = DIFFICULTIES[max(0, min(len(DIFFICULTIES) - 1, difficulty_idx))]
        rng = random.Random(actual_seed)
        game = cls(difficulty=diff, seed=actual_seed, rng=rng)
        game._init_stars()
        game.popups.append(
            FloatingText(game.width // 2 - 3, 8.0, "WAVE 1", 1.8, CP_HUD, vy=-1.2)
        )
        return game

    def _init_stars(self) -> None:
        self.stars = [
            Star(
                x=self.rng.randint(1, self.width - 2),
                y=self.rng.uniform(1.0, self.height - 2.0),
                speed=self.rng.choice((6.0, 12.0, 20.0)),
                bright=self.rng.random() < 0.3,
            )
            for _ in range(42)
        ]

    def move_player(self, dx: int, dy: int) -> None:
        """Immediate snappy dodge step."""
        if self.status != "playing":
            return
        step_x = dx * 2
        step_y = dy * 1
        self.player.x = max(2.0, min(self.width - 3.0, self.player.x + step_x))
        self.player.y = max(2.0, min(self.height - 2.0, self.player.y + step_y))

    def dash(self, dx: int, dy: int) -> bool:
        """High-speed blink dodge with brief invulnerability."""
        if self.status != "playing" or self.player.dash_cooldown > 0:
            return False
        if dx == 0 and dy == 0:
            return False
        old_x, old_y = self.player.x, self.player.y
        self.player.x = max(2.0, min(self.width - 3.0, self.player.x + dx * 7))
        self.player.y = max(2.0, min(self.height - 2.0, self.player.y + dy * 4))
        self.player.dash_cooldown = 1.4
        self.player.invuln_timer = max(self.player.invuln_timer, 0.24)
        for t in (0.2, 0.5, 0.8):
            px = old_x + (self.player.x - old_x) * t
            py = old_y + (self.player.y - old_y) * t
            self.particles.append(
                Particle(px, py, 0.0, 2.0, 0.22, "~", CP_CHRONO)
            )
        return True

    def trigger_bomb(self) -> bool:
        """Detonate a Nova Bomb: clears enemy bullets and blasts all hostiles."""
        if self.status != "playing" or self.player.bombs <= 0:
            return False
        self.player.bombs -= 1
        self.player.invuln_timer = max(self.player.invuln_timer, 1.0)
        self.shake_timer = 0.35
        self.flash_timer = 0.15

        cleared_bullets = 0
        kept: List[Bullet] = []
        for b in self.bullets:
            if b.from_player:
                kept.append(b)
            else:
                cleared_bullets += 1
                self.particles.append(
                    Particle(b.x, b.y, 0.0, 0.0, 0.25, "*", CP_CHRONO)
                )
        self.bullets = kept

        for enemy in list(self.enemies):
            enemy.laser_state = "idle"
            enemy.laser_timer = 0.0
            self._damage_enemy(enemy, 14)

        bonus = cleared_bullets * 10
        self.score += bonus
        self.popups.append(
            FloatingText(
                int(self.player.x) - 5,
                max(2.0, self.player.y - 2),
                "NOVA SHOCKWAVE!",
                1.1,
                CP_CHRONO,
            )
        )
        return True

    def fire_player_weapons(self) -> None:
        """Fire player cannons according to current weapon_level."""
        px, py = self.player.x, self.player.y
        lvl = self.player.weapon_level
        if lvl == 1:
            self.bullets.append(Bullet(px, py - 1, 0.0, -34.0, True, 1, kind="normal"))
        elif lvl == 2:
            self.bullets.append(Bullet(px - 1, py - 1, 0.0, -35.0, True, 1, kind="normal"))
            self.bullets.append(Bullet(px + 1, py - 1, 0.0, -35.0, True, 1, kind="normal"))
        else:
            self.bullets.append(Bullet(px - 1, py - 1, 0.0, -36.0, True, 1, kind="normal"))
            self.bullets.append(Bullet(px + 1, py - 1, 0.0, -36.0, True, 1, kind="normal"))
            self.bullets.append(Bullet(px - 2, py - 1, -8.0, -32.0, True, 1, kind="diag_l"))
            self.bullets.append(Bullet(px + 2, py - 1, 8.0, -32.0, True, 1, kind="diag_r"))
        self.player.fire_cooldown = 0.14 if lvl >= 2 else 0.16

    def update(self, dt: float) -> None:
        """Advance simulation by dt seconds."""
        if self.status != "playing":
            return

        self.elapsed += dt
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
        if self.flash_timer > 0:
            self.flash_timer = max(0.0, self.flash_timer - dt)

        p = self.player
        p.fire_cooldown = max(0.0, p.fire_cooldown - dt)
        p.invuln_timer = max(0.0, p.invuln_timer - dt)
        p.dash_cooldown = max(0.0, p.dash_cooldown - dt)
        p.chrono_timer = max(0.0, p.chrono_timer - dt)
        if p.combo_timer > 0:
            p.combo_timer = max(0.0, p.combo_timer - dt)
            if p.combo_timer == 0:
                p.multiplier = 1

        if p.auto_fire and p.fire_cooldown <= 0:
            self.fire_player_weapons()

        # Background parallax stars
        star_scale = 0.45 if p.chrono_timer > 0 else 1.0
        for s in self.stars:
            s.y += s.speed * star_scale * dt
            if s.y >= self.height - 1:
                s.y = 1.0
                s.x = self.rng.randint(1, self.width - 2)

        enemy_dt = dt * (0.38 if p.chrono_timer > 0 else 1.0)
        self._update_waves_and_spawns(enemy_dt)
        self._update_enemies(enemy_dt)
        self._update_bullets(dt, enemy_dt)
        self._update_powerups(dt)
        self._update_particles(dt)

    def _has_boss(self) -> bool:
        return any(e.kind == "boss" for e in self.enemies)

    def _update_waves_and_spawns(self, dt: float) -> None:
        if not self._has_boss():
            self.wave_timer += dt
            if self.wave_timer >= 12.5:
                self.wave_timer = 0.0
                self.wave += 1
                self.popups.append(
                    FloatingText(
                        self.width // 2 - 3,
                        8.0,
                        f"WAVE {self.wave}",
                        1.8,
                        CP_HUD,
                        vy=-1.0,
                    )
                )
                if self.wave % 4 == 0:
                    self._spawn_boss()
                    return

        if self._has_boss():
            return

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self._spawn_wave_enemy()
            base_interval = max(0.38, 1.35 - self.wave * 0.08)
            self.spawn_timer = (base_interval / self.difficulty.spawn_rate_mult) * self.rng.uniform(0.75, 1.2)

    def _spawn_boss(self) -> None:
        eid = self.next_enemy_id
        self.next_enemy_id += 1
        hp = int((48 + self.wave * 10) * self.difficulty.enemy_hp_mult)
        boss = EnemyShip(
            id=eid,
            kind="boss",
            x=float(self.width // 2),
            y=3.0,
            vx=9.0,
            vy=0.0,
            hp=hp,
            max_hp=hp,
            fire_timer=1.1,
            score_value=1200 + self.wave * 200,
            width=10,
        )
        self.enemies.append(boss)
        self.popups.append(
            FloatingText(self.width // 2 - 9, 6.0, "! DREADNOUGHT DETECTED !", 2.2, CP_WARN, vy=0.0)
        )

    def _spawn_wave_enemy(self) -> None:
        eid = self.next_enemy_id
        self.next_enemy_id += 1
        roll = self.rng.random()
        hp_mult = self.difficulty.enemy_hp_mult * (1.0 + (self.wave - 1) * 0.08)
        sx = float(self.rng.randint(4, self.width - 5))

        if self.wave >= 3 and roll < 0.20:
            enemy = EnemyShip(
                id=eid,
                kind="laser_drone",
                x=sx,
                y=2.0,
                vx=self.rng.choice((-6.0, 6.0)),
                vy=2.5,
                hp=max(2, int(3 * hp_mult)),
                max_hp=max(2, int(3 * hp_mult)),
                fire_timer=1.0,
                score_value=140,
                width=3,
            )
        elif self.wave >= 2 and roll < 0.45:
            enemy = EnemyShip(
                id=eid,
                kind="bomber",
                x=sx,
                y=2.0,
                vx=0.0,
                vy=4.2,
                hp=max(3, int(5 * hp_mult)),
                max_hp=max(3, int(5 * hp_mult)),
                fire_timer=1.1,
                score_value=130,
                width=3,
            )
        elif roll < 0.72:
            enemy = EnemyShip(
                id=eid,
                kind="weaver",
                x=sx,
                y=2.0,
                vx=0.0,
                vy=6.5,
                hp=max(1, int(2 * hp_mult)),
                max_hp=max(1, int(2 * hp_mult)),
                fire_timer=1.2,
                score_value=90,
                phase=self.rng.uniform(0.0, 6.28),
            )
        else:
            enemy = EnemyShip(
                id=eid,
                kind="interceptor",
                x=sx,
                y=2.0,
                vx=self.rng.uniform(-3.0, 3.0),
                vy=8.5,
                hp=1,
                max_hp=1,
                fire_timer=0.9,
                score_value=70,
            )
        self.enemies.append(enemy)

    def _update_enemies(self, dt: float) -> None:
        bspeed = self.difficulty.bullet_speed_mult
        for enemy in list(self.enemies):
            if enemy.hit_flash > 0:
                enemy.hit_flash = max(0.0, enemy.hit_flash - dt)

            if enemy.kind == "weaver":
                enemy.phase += dt * 4.2
                enemy.x += math.sin(enemy.phase) * 14.0 * dt
                enemy.y += enemy.vy * dt
            elif enemy.kind == "laser_drone":
                if enemy.y < 5.0:
                    enemy.y += enemy.vy * dt
                else:
                    if enemy.laser_state == "idle":
                        enemy.x += enemy.vx * dt
                        if enemy.x <= 3 or enemy.x >= self.width - 4:
                            enemy.vx = -enemy.vx
                        enemy.fire_timer -= dt
                        if enemy.fire_timer <= 0:
                            enemy.laser_state = "warning"
                            enemy.laser_timer = 0.85
                    elif enemy.laser_state == "warning":
                        enemy.laser_timer -= dt
                        if enemy.laser_timer <= 0:
                            enemy.laser_state = "firing"
                            enemy.laser_timer = 0.35
                    elif enemy.laser_state == "firing":
                        enemy.laser_timer -= dt
                        if abs(self.player.x - enemy.x) <= 1.2 and self.player.y > enemy.y:
                            self._hit_player()
                        if enemy.laser_timer <= 0:
                            enemy.laser_state = "idle"
                            enemy.fire_timer = 1.8
            elif enemy.kind == "boss":
                enemy.x += enemy.vx * dt
                if enemy.x <= 7 or enemy.x >= self.width - 8:
                    enemy.vx = -enemy.vx
                    enemy.x = max(7.0, min(self.width - 8.0, enemy.x))
                enemy.fire_timer -= dt
                if enemy.fire_timer <= 0:
                    enemy.fire_timer = max(0.65, 1.25 - self.wave * 0.03)
                    # Fan burst
                    for angle_dx in (-10.0, -5.0, 0.0, 5.0, 10.0):
                        self.bullets.append(
                            Bullet(
                                enemy.x,
                                enemy.y + 1,
                                angle_dx * bspeed,
                                14.0 * bspeed,
                                False,
                                kind="fast",
                            )
                        )
                # Boss telegraphed dual laser
                if enemy.laser_state == "idle":
                    if self.rng.random() < dt * 0.28:
                        enemy.laser_state = "warning"
                        enemy.laser_timer = 0.95
                elif enemy.laser_state == "warning":
                    enemy.laser_timer -= dt
                    if enemy.laser_timer <= 0:
                        enemy.laser_state = "firing"
                        enemy.laser_timer = 0.42
                elif enemy.laser_state == "firing":
                    enemy.laser_timer -= dt
                    for lx in (enemy.x - 3, enemy.x + 3):
                        if abs(self.player.x - lx) <= 1.1:
                            self._hit_player()
                    if enemy.laser_timer <= 0:
                        enemy.laser_state = "idle"
            else:
                enemy.x += enemy.vx * dt
                enemy.y += enemy.vy * dt
                if enemy.x <= 2 or enemy.x >= self.width - 3:
                    enemy.vx = -enemy.vx

            enemy.x = max(2.0, min(self.width - 3.0, enemy.x))

            # Standard shooting
            if enemy.kind in ("interceptor", "weaver", "bomber"):
                enemy.fire_timer -= dt
                if enemy.fire_timer <= 0 and enemy.y < self.height - 6:
                    if enemy.kind == "bomber":
                        enemy.fire_timer = 1.65
                        for svx in (-6.5, 0.0, 6.5):
                            self.bullets.append(
                                Bullet(enemy.x, enemy.y + 1, svx * bspeed, 13.0 * bspeed, False)
                            )
                    else:
                        enemy.fire_timer = 1.45 if enemy.kind == "weaver" else 1.35
                        dx = self.player.x - enemy.x
                        dy = max(1.0, self.player.y - enemy.y)
                        dist = math.hypot(dx, dy)
                        spd = 16.0 * bspeed
                        self.bullets.append(
                            Bullet(
                                enemy.x,
                                enemy.y + 1,
                                (dx / dist) * spd,
                                (dy / dist) * spd,
                                False,
                            )
                        )

            # Ram collision with player
            half_w = max(1.0, enemy.width / 2.0)
            if abs(enemy.x - self.player.x) <= half_w + 0.6 and abs(enemy.y - self.player.y) <= 0.9:
                self._hit_player()
                if enemy.kind != "boss":
                    self._damage_enemy(enemy, 99)
                continue

            if enemy.y >= self.height - 1:
                self.enemies.remove(enemy)

    def _update_bullets(self, player_dt: float, enemy_dt: float) -> None:
        px, py = self.player.x, self.player.y
        kept: List[Bullet] = []

        for b in self.bullets:
            b_dt = player_dt if b.from_player else enemy_dt
            b.x += b.vx * b_dt
            b.y += b.vy * b_dt

            if b.x < 1 or b.x >= self.width - 1 or b.y < 1 or b.y >= self.height - 1:
                continue

            if b.from_player:
                hit_enemy = None
                for e in self.enemies:
                    half_w = max(0.9, e.width / 2.0 + 0.4)
                    if abs(b.x - e.x) <= half_w and abs(b.y - e.y) <= 0.8:
                        hit_enemy = e
                        break
                if hit_enemy is not None:
                    self._damage_enemy(hit_enemy, b.damage)
                    continue
            else:
                dist_x = abs(b.x - px)
                dist_y = abs(b.y - py)
                if dist_x <= 0.75 and dist_y <= 0.65:
                    self._hit_player()
                    continue
                # Near-miss graze check!
                if not b.grazed and dist_x <= 1.9 and dist_y <= 1.2:
                    b.grazed = True
                    self._register_graze()

            kept.append(b)

        self.bullets = kept

    def _register_graze(self) -> None:
        p = self.player
        self.grazes += 1
        p.combo_timer = 3.2
        pts = 25 * p.multiplier
        self.score += pts
        p.overdrive += 14
        if p.overdrive >= 100:
            p.overdrive -= 100
            p.bombs = min(5, p.bombs + 1)
            self.score += 300
            self.popups.append(
                FloatingText(int(p.x) - 5, max(2.0, p.y - 2), "OVERDRIVE +BOMB!", 1.1, CP_POWERUP_B)
            )
        else:
            self.popups.append(
                FloatingText(int(p.x) - 2, max(2.0, p.y - 1), f"GRAZE +{pts}", 0.55, CP_CHRONO)
            )

    def _damage_enemy(self, enemy: EnemyShip, dmg: int) -> None:
        enemy.hp -= dmg
        enemy.hit_flash = 0.08
        if enemy.hp > 0:
            return
        if enemy in self.enemies:
            self.enemies.remove(enemy)

        self.kills += 1
        p = self.player
        p.combo_timer = 3.0
        if self.kills % 4 == 0 and p.multiplier < 8:
            p.multiplier += 1
            self.best_combo = max(self.best_combo, p.multiplier)

        gained = int(enemy.score_value * p.multiplier * self.difficulty.score_mult)
        self.score += gained

        burst_count = 14 if enemy.kind == "boss" else 6
        for _ in range(burst_count):
            ang = self.rng.uniform(0, 6.28)
            spd = self.rng.uniform(4.0, 16.0)
            self.particles.append(
                Particle(
                    enemy.x,
                    enemy.y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd * 0.6,
                    self.rng.uniform(0.2, 0.5),
                    self.rng.choice(("*", "+", ".")),
                    CP_EXPLOSION,
                )
            )

        if enemy.kind == "boss":
            self.shake_timer = 0.45
            self.popups.append(
                FloatingText(int(enemy.x) - 6, enemy.y, f"BOSS +{gained}!", 1.5, CP_POWERUP_W)
            )
            self._spawn_powerup(enemy.x, enemy.y, forced="W")
        elif self.rng.random() < 0.22:
            self._spawn_powerup(enemy.x, enemy.y)

    def _spawn_powerup(
        self, x: float, y: float, forced: Optional[str] = None
    ) -> None:
        if forced is not None:
            kind = forced
        else:
            roll = self.rng.random()
            if roll < 0.30:
                kind = "W"
            elif roll < 0.55:
                kind = "S"
            elif roll < 0.78:
                kind = "T"
            elif roll < 0.90:
                kind = "B"
            else:
                kind = "H"
        self.powerups.append(Powerup(x=x, y=y, vy=6.5, kind=kind))

    def _update_powerups(self, dt: float) -> None:
        px, py = self.player.x, self.player.y
        kept: List[Powerup] = []
        for pw in self.powerups:
            pw.y += pw.vy * dt
            if pw.y >= self.height - 1:
                continue
            if abs(pw.x - px) <= 1.8 and abs(pw.y - py) <= 1.1:
                self._apply_powerup(pw)
                continue
            kept.append(pw)
        self.powerups = kept

    def _apply_powerup(self, pw: Powerup) -> None:
        p = self.player
        if pw.kind == "W":
            if p.weapon_level < 3:
                p.weapon_level += 1
                label, color = f"WEAPON LV.{p.weapon_level}!", CP_POWERUP_W
            else:
                self.score += 250
                label, color = "MAX WEAPON +250", CP_POWERUP_W
        elif pw.kind == "S":
            p.shield = min(3, p.shield + 1)
            label, color = "SHIELD +1", CP_POWERUP_S
        elif pw.kind == "T":
            p.chrono_timer = 5.0
            label, color = "CHRONO SLOW!", CP_POWERUP_T
        elif pw.kind == "B":
            p.bombs = min(5, p.bombs + 1)
            label, color = "NOVA BOMB +1", CP_POWERUP_B
        else:
            p.hp = min(p.max_hp, p.hp + 1)
            label, color = "HULL REPAIR +1", CP_POWERUP_S
        self.popups.append(FloatingText(int(p.x) - 4, max(2.0, p.y - 2), label, 1.0, color))

    def _hit_player(self) -> None:
        p = self.player
        if p.invuln_timer > 0:
            return
        p.invuln_timer = 1.15
        p.multiplier = 1
        p.combo_timer = 0.0
        self.shake_timer = 0.25
        self.flash_timer = 0.12

        if p.shield > 0:
            p.shield -= 1
            self.popups.append(
                FloatingText(int(p.x) - 5, max(2.0, p.y - 2), "SHIELD BREAK!", 0.9, CP_POWERUP_S)
            )
            return

        p.hp -= 1
        if p.hp <= 0:
            p.hp = 0
            self.status = "gameover"

    def _update_particles(self, dt: float) -> None:
        kept_p: List[Particle] = []
        for pt in self.particles:
            pt.life -= dt
            if pt.life <= 0:
                continue
            pt.x += pt.vx * dt
            pt.y += pt.vy * dt
            if 1 <= pt.x < self.width - 1 and 1 <= pt.y < self.height - 1:
                kept_p.append(pt)
        self.particles = kept_p

        kept_pop: List[FloatingText] = []
        for pop in self.popups:
            pop.life -= dt
            if pop.life <= 0:
                continue
            pop.y += pop.vy * dt
            kept_pop.append(pop)
        self.popups = kept_pop
