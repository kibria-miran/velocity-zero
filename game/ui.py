"""Real-time curses renderer and input loop for VELOCITY // ZERO."""

import curses
import time
from typing import Dict, Optional, Tuple

from .constants import (
    ARENA_HEIGHT,
    ARENA_WIDTH,
    CP_BEAM,
    CP_BOSS,
    CP_BULLET_ENEMY,
    CP_BULLET_PLAYER,
    CP_CHRONO,
    CP_DEFAULT,
    CP_ENEMY_HEAVY,
    CP_ENEMY_LASER,
    CP_ENEMY_LIGHT,
    CP_EXPLOSION,
    CP_HUD,
    CP_PLAYER,
    CP_PLAYER_SHIELD,
    CP_POWERUP_B,
    CP_POWERUP_S,
    CP_POWERUP_T,
    CP_POWERUP_W,
    CP_STAR_BRIGHT,
    CP_STAR_DIM,
    CP_WARN,
    DIFFICULTIES,
    MIN_TERM_HEIGHT,
    MIN_TERM_WIDTH,
    TICK_DT,
    get_glyph,
)
from .engine import ArcadeGame
from .scores import ScoreEntry, load_scores, save_score

MOVE_KEYS: Dict[int, Tuple[int, int]] = {
    curses.KEY_UP: (0, -1),
    curses.KEY_DOWN: (0, 1),
    curses.KEY_LEFT: (-1, 0),
    curses.KEY_RIGHT: (1, 0),
    ord("w"): (0, -1),
    ord("s"): (0, 1),
    ord("a"): (-1, 0),
    ord("d"): (1, 0),
    ord("W"): (0, -1),
    ord("S"): (0, 1),
    ord("A"): (-1, 0),
    ord("D"): (1, 0),
}

DASH_KEYS: Dict[int, Tuple[int, int]] = {
    ord("i"): (0, -1),
    ord("k"): (0, 1),
    ord("j"): (-1, 0),
    ord("l"): (1, 0),
    ord("I"): (0, -1),
    ord("K"): (0, 1),
    ord("J"): (-1, 0),
    ord("L"): (1, 0),
    ord("q"): (-1, 0),
    ord("Q"): (-1, 0),
}


def init_colors() -> None:
    """Initialize neon arcade color pairs."""
    if not curses.has_colors():
        return
    curses.start_color()
    try:
        curses.use_default_colors()
        bg = -1
    except curses.error:
        bg = curses.COLOR_BLACK

    pairs = [
        (CP_DEFAULT, curses.COLOR_WHITE, bg),
        (CP_PLAYER, curses.COLOR_CYAN, bg),
        (CP_PLAYER_SHIELD, curses.COLOR_GREEN, bg),
        (CP_BULLET_PLAYER, curses.COLOR_CYAN, bg),
        (CP_BULLET_ENEMY, curses.COLOR_RED, bg),
        (CP_ENEMY_LIGHT, curses.COLOR_YELLOW, bg),
        (CP_ENEMY_HEAVY, curses.COLOR_MAGENTA, bg),
        (CP_ENEMY_LASER, curses.COLOR_RED, bg),
        (CP_BOSS, curses.COLOR_RED, bg),
        (CP_WARN, curses.COLOR_YELLOW, bg),
        (CP_BEAM, curses.COLOR_RED, bg),
        (CP_POWERUP_W, curses.COLOR_YELLOW, bg),
        (CP_POWERUP_S, curses.COLOR_GREEN, bg),
        (CP_POWERUP_T, curses.COLOR_CYAN, bg),
        (CP_POWERUP_B, curses.COLOR_MAGENTA, bg),
        (CP_STAR_DIM, curses.COLOR_BLUE, bg),
        (CP_STAR_BRIGHT, curses.COLOR_WHITE, bg),
        (CP_HUD, curses.COLOR_CYAN, bg),
        (CP_EXPLOSION, curses.COLOR_YELLOW, bg),
        (CP_CHRONO, curses.COLOR_CYAN, bg),
    ]
    for pair_id, fg, pair_bg in pairs:
        try:
            curses.init_pair(pair_id, fg, pair_bg)
        except curses.error:
            pass


def _color(pair_id: int, attr: int = 0) -> int:
    if curses.has_colors():
        return curses.color_pair(pair_id) | attr
    return attr


def _safe_add(
    win: curses.window, y: int, x: int, text: str, attr: int = 0
) -> None:
    max_y, max_x = win.getmaxyx()
    if y < 0 or y >= max_y or x >= max_x:
        return
    if x < 0:
        text = text[-x:]
        x = 0
    avail = max_x - x - (1 if y == max_y - 1 else 0)
    if avail <= 0 or not text:
        return
    try:
        win.addnstr(y, x, text, avail, attr)
    except curses.error:
        pass


def _bar(current: float, maximum: float, width: int = 12, ascii_mode: bool = False) -> str:
    if maximum <= 0:
        return ""
    filled = max(0, min(width, round((current / maximum) * width)))
    fill_ch = "#" if ascii_mode else "█"
    empty_ch = "-" if ascii_mode else "░"
    return f"[{fill_ch * filled}{empty_ch * (width - filled)}]"


class ArcadeUI:
    """Manages title menu, real-time arcade loop, and score screen."""

    def __init__(self, stdscr: curses.window, ascii_mode: bool = True) -> None:
        self.stdscr = stdscr
        self.ascii_mode = ascii_mode
        self.diff_idx = 1  # Default ARCADE
        self.last_move_dir: Tuple[int, int] = (1, 0)

    def run(self, initial_seed: Optional[int] = None) -> None:
        curses.curs_set(0)
        self.stdscr.keypad(True)
        init_colors()

        while True:
            action = self._title_screen()
            if action == "quit":
                return
            seed = initial_seed
            initial_seed = None
            game = ArcadeGame.new_run(difficulty_idx=self.diff_idx, seed=seed)
            res = self._play_loop(game)
            if res == "quit":
                return

    def _check_size(self) -> bool:
        h, w = self.stdscr.getmaxyx()
        if w >= MIN_TERM_WIDTH and h >= MIN_TERM_HEIGHT:
            return True
        self.stdscr.erase()
        m1 = f"Terminal too small ({w}x{h})."
        m2 = f"Resize to at least {MIN_TERM_WIDTH}x{MIN_TERM_HEIGHT}."
        _safe_add(self.stdscr, max(0, h // 2 - 1), max(0, (w - len(m1)) // 2), m1, _color(CP_BULLET_ENEMY, curses.A_BOLD))
        _safe_add(self.stdscr, max(0, h // 2), max(0, (w - len(m2)) // 2), m2, _color(CP_DEFAULT))
        self.stdscr.refresh()
        return False

    def _title_screen(self) -> str:
        self.stdscr.nodelay(False)
        scores = load_scores()
        while True:
            if not self._check_size():
                ch = self.stdscr.getch()
                if ch in (ord("q"), ord("Q")):
                    return "quit"
                continue

            self.stdscr.erase()
            h, w = self.stdscr.getmaxyx()
            title = [
                "██╗   ██╗███████╗██╗      ██████╗  ██████╗██╗████████╗██╗   ██╗    ███████╗███████╗██████╗  ██████╗ ",
                "██║   ██║██╔════╝██║     ██╔═══██╗██╔════╝██║╚══██╔══╝╚██╗ ██╔╝    ╚══███╔╝██╔════╝██╔══██╗██╔═══██╗",
                "██║   ██║█████╗  ██║     ██║   ██║██║     ██║   ██║    ╚████╔╝       ███╔╝ █████╗  ██████╔╝██║   ██║",
                "╚██╗ ██╔╝██╔══╝  ██║     ██║   ██║██║     ██║   ██║     ╚██╔╝       ███╔╝  ██╔══╝  ██╔══██╗██║   ██║",
                " ╚████╔╝ ███████╗███████╗╚██████╔╝╚██████╗██║   ██║      ██║       ███████╗███████╗██║  ██║╚██████╔╝",
                "  ╚═══╝  ╚══════╝╚══════╝ ╚═════╝  ╚═════╝╚═╝   ╚═╝      ╚═╝       ╚══════╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ",
            ]
            short_title = [
                "=== V E L O C I T Y  //  Z E R O ===",
                "Real-Time Terminal Reflex Shooter",
            ]
            art = short_title if (self.ascii_mode or w < 104) else title
            sy = max(1, h // 2 - 12)
            for i, line in enumerate(art):
                _safe_add(self.stdscr, sy + i, max(0, (w - len(line)) // 2), line, _color(CP_HUD, curses.A_BOLD))

            sub = "Dodge laser locks, graze bullets for OVERDRIVE, and survive the Dreadnought waves!"
            _safe_add(self.stdscr, sy + len(art) + 1, max(0, (w - len(sub)) // 2), sub, _color(CP_DEFAULT))

            diff_y = sy + len(art) + 3
            diff_line = "Difficulty [Left/Right]:  "
            for idx, d in enumerate(DIFFICULTIES):
                tag = f"[{d.name}]" if idx == self.diff_idx else f" {d.name} "
                diff_line += tag + "  "
            _safe_add(self.stdscr, diff_y, max(0, (w - len(diff_line)) // 2), diff_line, _color(CP_POWERUP_W, curses.A_BOLD))

            menu_y = diff_y + 2
            opts = [
                "[Enter / Space] LAUNCH FIGHTER",
                "[H] Controls & Mechanics",
                "[Q] Quit",
            ]
            for i, opt in enumerate(opts):
                attr = _color(CP_PLAYER_SHIELD, curses.A_BOLD) if i == 0 else _color(CP_DEFAULT)
                _safe_add(self.stdscr, menu_y + i, max(0, (w - len(opt)) // 2), opt, attr)

            board_y = menu_y + len(opts) + 2
            _safe_add(self.stdscr, board_y, max(0, (w - 28) // 2), "--- TOP REFLEX RECORDS ---", _color(CP_HUD, curses.A_BOLD))
            if not scores:
                msg = "No flights recorded yet."
                _safe_add(self.stdscr, board_y + 1, max(0, (w - len(msg)) // 2), msg, _color(CP_DEFAULT, curses.A_DIM))
            else:
                for i, e in enumerate(scores[:5]):
                    row = f"{i + 1}. {e.score:>6} pts | W{e.wave:<2} | {e.kills:>3} K | {e.grazes:>2} GZ | {e.difficulty}"
                    _safe_add(self.stdscr, board_y + 1 + i, max(0, (w - len(row)) // 2), row, _color(CP_DEFAULT))

            self.stdscr.refresh()
            ch = self.stdscr.getch()
            if ch in (10, 13, curses.KEY_ENTER, ord(" "), ord("n"), ord("N")):
                return "play"
            if ch in (curses.KEY_LEFT, ord("a"), ord("A")):
                self.diff_idx = (self.diff_idx - 1) % len(DIFFICULTIES)
            elif ch in (curses.KEY_RIGHT, ord("d"), ord("D")):
                self.diff_idx = (self.diff_idx + 1) % len(DIFFICULTIES)
            elif ch in (ord("h"), ord("H"), ord("?")):
                self._help_screen()
            elif ch in (ord("q"), ord("Q")):
                return "quit"

    def _help_screen(self) -> None:
        self.stdscr.erase()
        h, w = self.stdscr.getmaxyx()
        lines = [
            "=== VELOCITY // ZERO - PILOT BRIEFING ===",
            "",
            "FLIGHT & DODGE:",
            "  Arrow Keys or W/A/S/D : Snappy dodge movement",
            "  E                     : Blink Dash in last move direction (brief invuln!)",
            "  I / J / K / L         : Instant Blink Dash Up / Left / Down / Right",
            "  Space or B            : Detonate NOVA BOMB (clears all bullets & blasts foes)",
            "  F                     : Toggle Auto-Fire (ON by default)  |  Z: Manual Fire",
            "  P                     : Pause / Resume                    |  X: Abort Flight",
            "",
            "GRAZE & OVERDRIVE:",
            "  Pass right next to enemy bullets to GRAZE them -> builds Combo Multiplier (up to x8)",
            "  and fills OVERDRIVE. At 100% Overdrive you earn a FREE Nova Bomb!",
            "",
            "POWERUPS:",
            "  [W] Weapon Upgrade (Lv1 -> Lv3 Spread)   [S] Energy Shield",
            "  [T] Chrono-Slow (Bullet Time!)           [B] +1 Nova Bomb   [H] +1 Hull",
            "",
            "Press any key to return...",
        ]
        sy = max(1, (h - len(lines)) // 2)
        for i, line in enumerate(lines):
            attr = _color(CP_HUD, curses.A_BOLD) if i == 0 else _color(CP_DEFAULT)
            _safe_add(self.stdscr, sy + i, max(2, (w - 82) // 2), line, attr)
        self.stdscr.refresh()
        self.stdscr.getch()

    def _play_loop(self, game: ArcadeGame) -> str:
        self.stdscr.nodelay(True)
        last_t = time.monotonic()
        score_saved = False

        while True:
            now = time.monotonic()
            dt = min(0.06, now - last_t)
            last_t = now

            if not self._check_size():
                curses.napms(40)
                ch = self.stdscr.getch()
                if ch in (ord("q"), ord("Q")):
                    return "quit"
                continue

            # Drain pending input without stalling frame rate
            move_budget = 2
            while True:
                ch = self.stdscr.getch()
                if ch == -1:
                    break
                if ch == curses.KEY_RESIZE:
                    continue

                if game.status == "gameover":
                    if ch in (ord("r"), ord("R")):
                        game = ArcadeGame.new_run(difficulty_idx=self.diff_idx)
                        score_saved = False
                        break
                    if ch in (ord("m"), ord("M"), 10, 13):
                        return "menu"
                    if ch in (ord("q"), ord("Q")):
                        return "quit"
                    continue

                if ch in (ord("p"), ord("P")):
                    game.status = "paused" if game.status == "playing" else "playing"
                    continue
                if ch in (ord("x"), ord("X")):
                    return "menu"

                if game.status != "playing":
                    continue

                if ch in MOVE_KEYS and move_budget > 0:
                    dx, dy = MOVE_KEYS[ch]
                    self.last_move_dir = (dx, dy)
                    game.move_player(dx, dy)
                    move_budget -= 1
                elif ch in DASH_KEYS:
                    dx, dy = DASH_KEYS[ch]
                    self.last_move_dir = (dx, dy)
                    game.dash(dx, dy)
                elif ch in (ord("e"), ord("E")):
                    game.dash(*self.last_move_dir)
                elif ch in (ord(" "), ord("b"), ord("B")):
                    game.trigger_bomb()
                elif ch in (ord("f"), ord("F")):
                    game.player.auto_fire = not game.player.auto_fire
                elif ch in (ord("z"), ord("Z")):
                    if game.player.fire_cooldown <= 0:
                        game.fire_player_weapons()

            if game.status == "playing":
                game.update(dt)

            if game.status == "gameover" and not score_saved:
                save_score(
                    ScoreEntry(
                        score=game.score,
                        wave=game.wave,
                        kills=game.kills,
                        grazes=game.grazes,
                        difficulty=game.difficulty.name,
                    )
                )
                score_saved = True

            self._render(game)

            elapsed_frame = time.monotonic() - now
            sleep_ms = int(max(4, (TICK_DT - elapsed_frame) * 1000))
            curses.napms(sleep_ms)

    def _render(self, game: ArcadeGame) -> None:
        self.stdscr.erase()
        h, w = self.stdscr.getmaxyx()

        total_w = ARENA_WIDTH + 26
        ox = max(0, (w - total_w) // 2)
        oy = max(0, (h - ARENA_HEIGHT) // 2)

        if game.shake_timer > 0:
            ox += 1 if int(game.elapsed * 45) % 2 == 0 else -1
            ox = max(0, ox)

        self._render_arena(game, oy, ox)
        self._render_hud(game, oy, ox + ARENA_WIDTH + 2)

        if game.status == "paused":
            msg = "  PAUSED - PRESS [P] TO RESUME  |  [X] MENU  "
            _safe_add(self.stdscr, oy + ARENA_HEIGHT // 2, ox + max(1, (ARENA_WIDTH - len(msg)) // 2), msg, _color(CP_HUD, curses.A_REVERSE | curses.A_BOLD))
        elif game.status == "gameover":
            self._render_gameover(game, oy, ox)

        self.stdscr.refresh()

    def _render_arena(self, game: ArcadeGame, oy: int, ox: int) -> None:
        border_color = CP_EXPLOSION if game.flash_timer > 0 else (CP_CHRONO if game.player.chrono_timer > 0 else CP_HUD)
        b_attr = _color(border_color, curses.A_BOLD)

        if self.ascii_mode:
            top_b = "+" + "-" * (ARENA_WIDTH - 2) + "+"
            bot_b = top_b
            v_ch = "|"
        else:
            top_b = "╔" + "═" * (ARENA_WIDTH - 2) + "╗"
            bot_b = "╚" + "═" * (ARENA_WIDTH - 2) + "╝"
            v_ch = "║"

        _safe_add(self.stdscr, oy, ox, top_b, b_attr)
        _safe_add(self.stdscr, oy + ARENA_HEIGHT - 1, ox, bot_b, b_attr)
        for y in range(1, ARENA_HEIGHT - 1):
            _safe_add(self.stdscr, oy + y, ox, v_ch, b_attr)
            _safe_add(self.stdscr, oy + y, ox + ARENA_WIDTH - 1, v_ch, b_attr)

        # Stars
        for s in game.stars:
            sy = int(s.y)
            if 1 <= sy < ARENA_HEIGHT - 1:
                ch = "+" if s.bright else "."
                attr = _color(CP_STAR_BRIGHT if s.bright else CP_STAR_DIM, curses.A_DIM if not s.bright else 0)
                _safe_add(self.stdscr, oy + sy, ox + s.x, ch, attr)

        # Telegraphed laser warnings and beams (drawn under ships)
        for e in game.enemies:
            if e.laser_state == "idle":
                continue
            lanes = (int(e.x) - 3, int(e.x) + 3) if e.kind == "boss" else (int(e.x),)
            for lx in lanes:
                if not (1 <= lx < ARENA_WIDTH - 1):
                    continue
                if e.laser_state == "warning":
                    ch = get_glyph("warn_line", self.ascii_mode)
                    attr = _color(CP_WARN, curses.A_BOLD)
                else:
                    ch = get_glyph("beam_line", self.ascii_mode)
                    attr = _color(CP_BEAM, curses.A_BOLD | curses.A_REVERSE)
                for ly in range(int(e.y) + 1, ARENA_HEIGHT - 1):
                    _safe_add(self.stdscr, oy + ly, ox + lx, ch, attr)

        # Particles
        for pt in game.particles:
            px, py = int(round(pt.x)), int(round(pt.y))
            if 1 <= px < ARENA_WIDTH - 1 and 1 <= py < ARENA_HEIGHT - 1:
                _safe_add(self.stdscr, oy + py, ox + px, pt.char, _color(pt.color_pair, curses.A_BOLD))

        # Powerups
        p_colors = {
            "W": CP_POWERUP_W,
            "S": CP_POWERUP_S,
            "T": CP_POWERUP_T,
            "B": CP_POWERUP_B,
            "H": CP_POWERUP_S,
        }
        for pw in game.powerups:
            px, py = int(round(pw.x)), int(round(pw.y))
            if 1 <= px < ARENA_WIDTH - 2 and 1 <= py < ARENA_HEIGHT - 1:
                _safe_add(
                    self.stdscr,
                    oy + py,
                    ox + px - 1,
                    f"[{pw.kind}]",
                    _color(p_colors.get(pw.kind, CP_HUD), curses.A_BOLD),
                )

        # Bullets
        for b in game.bullets:
            bx, by = int(round(b.x)), int(round(b.y))
            if not (1 <= bx < ARENA_WIDTH - 1 and 1 <= by < ARENA_HEIGHT - 1):
                continue
            if b.from_player:
                gkey = (
                    "p_bullet_diag_l"
                    if b.kind == "diag_l"
                    else "p_bullet_diag_r"
                    if b.kind == "diag_r"
                    else "p_bullet"
                )
                _safe_add(self.stdscr, oy + by, ox + bx, get_glyph(gkey, self.ascii_mode), _color(CP_BULLET_PLAYER, curses.A_BOLD))
            else:
                gkey = "e_bullet_fast" if b.kind == "fast" else "e_bullet"
                _safe_add(self.stdscr, oy + by, ox + bx, get_glyph(gkey, self.ascii_mode), _color(CP_BULLET_ENEMY, curses.A_BOLD))

        # Enemies
        boss_ref = None
        for e in game.enemies:
            ex, ey = int(round(e.x)), int(round(e.y))
            sprite = get_glyph(e.kind, self.ascii_mode)
            sx = ex - len(sprite) // 2
            c_id = (
                CP_BOSS
                if e.kind == "boss"
                else CP_ENEMY_LASER
                if e.kind == "laser_drone"
                else CP_ENEMY_HEAVY
                if e.kind == "bomber"
                else CP_ENEMY_LIGHT
            )
            attr = _color(CP_DEFAULT if e.hit_flash > 0 else c_id, curses.A_BOLD)
            _safe_add(self.stdscr, oy + ey, ox + sx, sprite, attr)
            if e.kind == "boss":
                boss_ref = e

        # Boss HP Bar inside top of arena
        if boss_ref is not None:
            bar_str = f" DREADNOUGHT {_bar(boss_ref.hp, boss_ref.max_hp, 20, self.ascii_mode)} "
            _safe_add(self.stdscr, oy + 1, ox + max(2, (ARENA_WIDTH - len(bar_str)) // 2), bar_str, _color(CP_BOSS, curses.A_BOLD))

        # Player Ship
        p = game.player
        px, py = int(round(p.x)), int(round(p.y))
        blink_hide = p.invuln_timer > 0 and int(game.elapsed * 20) % 2 == 1
        if not blink_hide:
            ship = get_glyph("player", self.ascii_mode)
            ship_color = CP_PLAYER_SHIELD if p.shield > 0 else CP_PLAYER
            _safe_add(self.stdscr, oy + py, ox + px - 1, ship, _color(ship_color, curses.A_BOLD))

        # Popups
        for pop in game.popups:
            py_i = int(round(pop.y))
            if 1 <= py_i < ARENA_HEIGHT - 1:
                px_i = max(1, min(ARENA_WIDTH - len(pop.text) - 1, pop.x))
                _safe_add(self.stdscr, oy + py_i, ox + px_i, pop.text, _color(pop.color_pair, curses.A_BOLD))

    def _render_hud(self, game: ArcadeGame, oy: int, hx: int) -> None:
        p = game.player
        y = oy
        _safe_add(self.stdscr, y, hx, "VELOCITY // ZERO", _color(CP_HUD, curses.A_BOLD))
        y += 1
        _safe_add(self.stdscr, y, hx, f"MODE: {game.difficulty.name}  WAVE: {game.wave}", _color(CP_DEFAULT))
        y += 2

        _safe_add(self.stdscr, y, hx, f"SCORE : {game.score:>8}", _color(CP_POWERUP_W, curses.A_BOLD))
        y += 1
        combo_c = CP_CHRONO if p.multiplier >= 4 else CP_DEFAULT
        _safe_add(self.stdscr, y, hx, f"COMBO : x{p.multiplier}  GRAZE: {game.grazes}", _color(combo_c, curses.A_BOLD))
        y += 1
        _safe_add(self.stdscr, y, hx, f"KILLS : {game.kills:>8}", _color(CP_DEFAULT))
        y += 2

        hp_c = CP_BULLET_ENEMY if p.hp <= 1 else CP_PLAYER_SHIELD
        _safe_add(self.stdscr, y, hx, f"HULL   {_bar(p.hp, p.max_hp, 10, self.ascii_mode)} {p.hp}/{p.max_hp}", _color(hp_c, curses.A_BOLD))
        y += 1
        sh_marks = ("*" if self.ascii_mode else "◆") * p.shield
        _safe_add(self.stdscr, y, hx, f"SHIELD [{sh_marks:<3}]", _color(CP_PLAYER_SHIELD, curses.A_BOLD))
        y += 1
        _safe_add(self.stdscr, y, hx, f"WEAPON LV.{p.weapon_level}  ({'AUTO' if p.auto_fire else 'MAN'})", _color(CP_POWERUP_W))
        y += 1
        _safe_add(self.stdscr, y, hx, f"BOMBS  [{('*' * p.bombs):<5}]", _color(CP_POWERUP_B, curses.A_BOLD))
        y += 2

        _safe_add(self.stdscr, y, hx, f"OVERDRIVE {_bar(p.overdrive, 100, 10, self.ascii_mode)}", _color(CP_CHRONO))
        y += 1
        dash_txt = "DASH READY" if p.dash_cooldown <= 0 else f"DASH {p.dash_cooldown:.1f}s"
        _safe_add(self.stdscr, y, hx, dash_txt, _color(CP_PLAYER_SHIELD if p.dash_cooldown <= 0 else CP_WARN))
        y += 1
        if p.chrono_timer > 0:
            _safe_add(self.stdscr, y, hx, f"CHRONO SLOW: {p.chrono_timer:.1f}s", _color(CP_CHRONO, curses.A_BOLD))
        y += 2

        _safe_add(self.stdscr, y, hx, "CONTROLS", _color(CP_HUD, curses.A_BOLD))
        y += 1
        controls = [
            "WASD/Arr : Dodge",
            "IJKL / E : Blink Dash",
            "Space/B  : Nova Bomb",
            "F        : Auto-Fire",
            "P / X    : Pause / Menu",
        ]
        for line in controls:
            _safe_add(self.stdscr, y, hx, line, _color(CP_DEFAULT, curses.A_DIM))
            y += 1

    def _render_gameover(self, game: ArcadeGame, oy: int, ox: int) -> None:
        lines = [
            "=== SHIP DESTROYED ===",
            f"FINAL SCORE : {game.score}",
            f"WAVE REACHED: {game.wave}",
            f"KILLS / GRAZES: {game.kills} / {game.grazes}",
            f"PEAK COMBO  : x{game.best_combo}",
            "",
            "[R] RETRY   [M/Enter] MENU   [Q] QUIT",
        ]
        sy = oy + max(2, (ARENA_HEIGHT - len(lines)) // 2)
        for i, line in enumerate(lines):
            attr = _color(CP_BULLET_ENEMY, curses.A_BOLD | curses.A_REVERSE) if i == 0 else _color(CP_DEFAULT, curses.A_REVERSE | curses.A_BOLD)
            _safe_add(self.stdscr, sy + i, ox + max(2, (ARENA_WIDTH - len(line)) // 2), f" {line} ", attr)
