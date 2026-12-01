"""Automated tests for VELOCITY // ZERO."""

from pathlib import Path
import tempfile
import unittest

from game.constants import TICK_DT
from game.engine import ArcadeGame
from game.entities import Bullet, EnemyShip, Powerup
from game.scores import ScoreEntry, load_scores, save_score


class ArcadeEngineTests(unittest.TestCase):
    def test_move_and_dash_stay_within_arena_bounds(self) -> None:
        game = ArcadeGame.new_run(difficulty_idx=1, seed=42)
        for _ in range(40):
            game.move_player(-1, -1)
        self.assertGreaterEqual(game.player.x, 2.0)
        self.assertGreaterEqual(game.player.y, 2.0)

        self.assertTrue(game.dash(1, 1))
        self.assertGreater(game.player.invuln_timer, 0.0)
        self.assertGreater(game.player.dash_cooldown, 0.0)
        # Cannot dash again while on cooldown
        self.assertFalse(game.dash(1, 0))

    def test_graze_triggers_overdrive_and_grants_bomb(self) -> None:
        game = ArcadeGame.new_run(difficulty_idx=1, seed=10)
        game.enemies.clear()
        game.player.x = 28.0
        game.player.y = 20.0
        game.player.overdrive = 90
        start_bombs = game.player.bombs

        # Bullet passing within graze radius without hitting core
        game.bullets.append(Bullet(x=29.4, y=20.0, vx=0.0, vy=5.0, from_player=False))
        game.update(TICK_DT)
        self.assertEqual(game.grazes, 1)
        self.assertEqual(game.player.bombs, start_bombs + 1)

    def test_nova_bomb_clears_enemy_bullets_and_damages_enemies(self) -> None:
        game = ArcadeGame.new_run(difficulty_idx=1, seed=99)
        game.enemies.clear()
        game.enemies.append(
            EnemyShip(
                id=1,
                kind="interceptor",
                x=20.0,
                y=8.0,
                vx=0.0,
                vy=0.0,
                hp=5,
                max_hp=5,
                fire_timer=1.0,
                score_value=70,
            )
        )
        game.bullets.append(Bullet(x=15.0, y=12.0, vx=0.0, vy=10.0, from_player=False))
        game.bullets.append(Bullet(x=20.0, y=18.0, vx=0.0, vy=-20.0, from_player=True))

        bombs_before = game.player.bombs
        self.assertTrue(game.trigger_bomb())
        self.assertEqual(game.player.bombs, bombs_before - 1)
        self.assertEqual(len(game.enemies), 0)
        self.assertTrue(all(b.from_player for b in game.bullets))

    def test_weapon_shield_and_chrono_powerups(self) -> None:
        game = ArcadeGame.new_run(difficulty_idx=1, seed=55)
        game.player.x = 25.0
        game.player.y = 20.0
        game.player.shield = 0
        game.powerups.extend(
            [
                Powerup(25.0, 20.0, 0.0, "W"),
                Powerup(25.0, 20.0, 0.0, "S"),
                Powerup(25.0, 20.0, 0.0, "T"),
            ]
        )
        game.update(TICK_DT)
        self.assertEqual(game.player.weapon_level, 2)
        self.assertEqual(game.player.shield, 1)
        self.assertGreater(game.player.chrono_timer, 4.0)

    def test_shield_absorbs_hit_before_hull_damage(self) -> None:
        game = ArcadeGame.new_run(difficulty_idx=1, seed=77)
        game.player.shield = 1
        start_hp = game.player.hp
        game._hit_player()
        self.assertEqual(game.player.shield, 0)
        self.assertEqual(game.player.hp, start_hp)

        game.player.invuln_timer = 0.0
        game._hit_player()
        self.assertEqual(game.player.hp, start_hp - 1)

    def test_boss_wave_spawns_on_wave_four(self) -> None:
        game = ArcadeGame.new_run(difficulty_idx=1, seed=12)
        game.wave = 3
        game.wave_timer = 12.49
        game.update(0.1)
        self.assertEqual(game.wave, 4)
        self.assertTrue(any(e.kind == "boss" for e in game.enemies))


class CliAndGlyphTests(unittest.TestCase):
    def test_ascii_is_the_default_render_mode(self) -> None:
        from main import parse_args

        self.assertFalse(parse_args([]).unicode)

    def test_unicode_flag_enables_fancy_glyphs(self) -> None:
        from main import parse_args

        self.assertTrue(parse_args(["--unicode"]).unicode)

    def test_ascii_glyphs_are_pure_ascii(self) -> None:
        from game.constants import GLYPHS

        for key, (_unicode, ascii_glyph) in GLYPHS.items():
            self.assertTrue(
                ascii_glyph.isascii(), f"glyph {key!r} is not pure ASCII"
            )


class ScorePersistenceTests(unittest.TestCase):
    def test_save_and_load_sorted_scores(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scores.json"
            save_score(ScoreEntry(400, 2, 10, 4, "ARCADE"), path)
            save_score(ScoreEntry(2400, 6, 45, 19, "HYPER"), path)
            loaded = load_scores(path)
            self.assertEqual(len(loaded), 2)
            self.assertEqual(loaded[0].score, 2400)
            self.assertEqual(loaded[0].difficulty, "HYPER")


if __name__ == "__main__":
    unittest.main()
