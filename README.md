# VELOCITY // ZERO

A fast-paced, real-time terminal reflex arcade shooter written in pure Python (`curses`, zero external dependencies).

## Run

```bash
python3 main.py
```

Options:
- `--seed <int>` — start the first run with a fixed RNG seed
- `--unicode` — use fancy Unicode glyphs (box art, block bars, symbols); pure ASCII is the default

## Controls

| Key | Action |
| --- | --- |
| `W` `A` `S` `D` or `Arrow Keys` | Dodge movement |
| `I` `J` `K` `L` | Instant Blink Dash Up / Left / Down / Right (brief invulnerability) |
| `E` | Blink Dash in your last movement direction |
| `Space` or `B` | Detonate a Nova Bomb (clears all enemy bullets & damages hostiles) |
| `F` | Toggle Auto-Fire (ON by default) |
| `Z` | Manual Fire (when Auto-Fire is OFF) |
| `P` | Pause / Resume |
| `X` | Return to Main Menu |

## Mechanics
- **Graze & Overdrive**: Skim closely past enemy bullets without getting hit to trigger **GRAZE** bonuses, raise your **Combo Multiplier** (up to `x8`), and fill **Overdrive** to earn extra Nova Bombs.
- **Telegraphed Lasers**: Laser Drones and Dreadnought bosses paint a warning column before firing a full-column beam—blink dash or dodge clear before impact.
- **Powerups**: `[W]` Weapon Lv1–3 Spread, `[S]` Energy Shield, `[T]` Chrono-Slow (Bullet Time), `[B]` +1 Nova Bomb, `[H]` +1 Hull.
