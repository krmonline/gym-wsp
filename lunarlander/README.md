# LunarLander: 8 values, 4 actions, a non-linear teacher

**English** · [ภาษาไทย](../docs/th/lunarlander.md)

Follows [MountainCar](../mountaincar/README.md) with the same model (SmolLM2-135M-Instruct), no training. It starts by editing the 4 action rows of `lm_head`, then moves to neurons added to an MLP.

```bash
cd lunarlander
python lunarlander_wsp.py                         # DAgger 8 rounds with controls (~2 min)
python lunarlander_wsp.py --no-controls --save edit_nocontrols.npz
python record_replay.py edit_nocontrols.npz lunarlander_replay.html
python lunarlander_gate.py --save gate_edit.npz   # gate neurons in the last layer's MLP (~5 min)
python record_replay.py edit_nocontrols.npz lunarlander_replay.html --gate gate_edit.npz
python layer_probe.py                             # how well each layer reads the state
```

- **State:** 8 values (x, y, vx, vy, angle, angular velocity, left leg, right leg), ×20 and rounded to integers, written as `3 28 -5 -12 1 0 0 0:`
- **Actions:** `"0"` do nothing · `"1"` left engine · `"2"` main engine · `"3"` right engine
- **Teacher:** Gymnasium's heuristic on the rounded numbers (mean ≈256–263, landed (≥200) 19/20)

## Results (20 test games, seeds 1000–1019)

| | Landed (≥200) | Mean score | Ordinary text unchanged |
|---|---|---|---|
| Before | 0/20 | −325 | 100% |
| One-shot edit (data from teacher flying) | 0/10 | −266 | 2.0% |
| **DAgger 8 rounds, no controls** | **11/20** | 137 | 3.6% |
| DAgger, controls ×0.1 | 10/20 | 142 | 34.4% |
| DAgger, controls ×0.3 | 2/20 | 41 | 52.7% |
| DAgger, controls ×1 | 5/20 | 65 | 77.8% |
| **Gate neurons + DAgger 14 rounds** | **14/20** | 190 | **99.8%** (KL 0.0001) |
| Teacher | 19/20 | 256 | – |

20 games are noisy (e.g. ×0.3 below ×1). Re-measured on 50 fresh games (seeds 2000–2049):

| | Landed (50 fresh games) |
|---|---|
| lm_head DAgger, no controls | 30/50 |
| Gate neurons | 21/50 |
| Teacher | 48/50 |

The gate loses some game (42% vs 60%) but ordinary text barely changes, while lm_head has to give up almost all of it.

## Gate neurons (`lunarlander_gate.py`)

lm_head is left alone. 4 neurons are added to the MLP of the last layer (layer 30 counting from 1 · `layers[29]` in code, 1536 → 1540), one per action:

```
neuron a = SiLU(g·x) × (u_a·x)      x = input of the MLP at the last token
```

- **g (the gate):** ridge separates x of game prompts (g·x ≈ 6.4–8) from ordinary text (g·x < 0), so SiLU opens only for the game. Text not used in the fit opens the gate only 0.2%.
- **u_a (the readout):** ridge makes the neuron produce the required score change (targets M±4 as before), then DAgger
- **Write direction (down_proj):** the direction the 4 action rows of lm_head read as +1 for token a and 0 for the other 3 (divided by the rms of the residual, because of the final RMSNorm)

lm_head cannot do "only act when it is the game" because it is linear; the SiLU in the MLP can. This is a tiny expert with a hand-made router.

## Game only: which layer to edit (`lunarlander_game.py`)

For the "teacher" phase before RL, text preservation is dropped and the same recipe is used at every layer for comparison:
4 gate-style neurons + K=256 random SiLU neurons in the chosen layer's MLP, then DAgger 12 rounds
(32 games per round, best round picked on 16 games at seed 7000, tested on 50 fresh games at seed 2000; teacher 48/50).

A layer that is not the last must pass through the remaining layers before reaching the scores, so the Jacobian of the 4 action scores
with respect to the residual after that layer is **measured** (4 backward passes, no weight change) and treated as linear.
"Leak" = the part of the write that spills onto other actions, relative to the intended part.

| Layer | Leak | Landed (seed 1, 2) | Text unchanged |
|---|---|---|---|
| 5 | 123% | 0/50, 0/50 | 0–4% |
| 10 | 53% | 0/50, 1/50 | 0–3% |
| 20 | 21% | 33/50, 19/50 | 5–12% |
| 30 | 0.1% | 30/50, 24/50 | 9–10% |

Two layers: freeze the first edit (`--base-edit`) and fit layer 30 on top with another DAgger run.

| Setup | seed 2000 (teacher 48/50) | seed 9000 (teacher 43/50) |
|---|---|---|
| L30 alone (s1, s2) | 30, 24 | 24, 25 |
| L30 → L30 (2 variants) | 37, 37 | 27, 31 |
| L20 alone (s1, s2) | 33, 19 | **37**, 22 |
| L20 s1 → L30 (2 seeds) | 44, 40 | 37, 35 |

Seed 2000 is the set reported first; seed 9000 is fresh games never used to decide anything.
**On the fresh set, L30 on top of L20 does not help** (37 → 37, 35). The 44/50 came from a lucky L20 seed
plus the easier seed-2000 set, not from editing two layers.

Rules learned (1–2 seeds per setup, results swing about ±5 games):

1. **Measure the leak before editing.** A one-shot equation edit only works where the write is still nearly linear (about < 20%).
   Layers 5 and 10 read the game well (`layer_probe.py`) but cannot be written to: the problem is the way out, not the way in.
2. **For a single layer use layer 30.** Accurate and stable (24–30); layer 20 swings a lot (22–37) and needs several seeds to pick from.
3. **Fitting again on top helps a little** (L30 → L30: +3 to +6 on the fresh set); two layers add nothing measurable.
4. **Truly low layers need methods that know they are non-linear,** such as multi-step gradients or RL, not a single ridge solve.

```
python lunarlander_game.py --layer 20 --save game_L20_K256.npz
python lunarlander_game.py --layer 30 --base-edit game_L20_K256.npz --save game_L20_L30.npz
```

Try it yourself (`try_edit.py`, edits in order, lower layer first):

```
python try_edit.py game_L20_K256.npz game_L20_L30.npz --watch --verbose   # watch 3 games in a window
python try_edit.py game_L20_K256.npz game_L20_L30.npz --games 50 --seed 9000
python try_edit.py --teacher --games 50 --seed 9000                        # the teacher on the same seeds
python try_edit.py game_L20_K256.npz game_L20_L30.npz --text "The capital of France is"
```

On seeds 9000–9049: L20+L30 lands 37/50, the same as L20 alone; the teacher 43/50 (this set is harder than 2000+, where the teacher gets 48/50).
Ordinary text breaks: "The capital of France is" → "1222 2222…"

## Named prompt, RL and a GA teacher

All use the game-only recipe at layer 30 (4 gate neurons + 256 random SiLU), measured on 50 fresh games at seed 9000.

| Setup | Landed | Notes |
|---|---|---|
| bare-number prompt `3 28 -5 …:` | 25/50 | |
| named-value prompt `x=3 y=28 vx=-5 …:` | **35/50** | `game_L30_named.npz` (`prompt_formats.py`, `prompt_probe.py`) |
| + RL from the game score (fitted Q) | 31/50 | `rl_named.npz`, no teacher, does not help (val 43/50 but test drops) |
| Gymnasium heuristic teacher | 43/50 | 3 crashes |
| PSO teacher (MLP 8→16→4) | 19/50 | `pso_teacher.npz`, 25 crashes |
| **GA teacher** (MLP 8→16→4, 212 values) | **45/50** | `ga_teacher.npz`: population 128, 300 generations, 16 new games per generation, ~6 min on CPU |
| LLM + named prompt, taught by the GA teacher (12 rounds) | **41/50** | `game_L30_named_ga.npz`, **no crashes** |
| same, 20 rounds | 41/50 | best at round 12; more rounds do not help |
| same learner fed the numbers directly (no LLM) | 46/50 | `raw_baseline.py`, the recipe's ceiling (with the heuristic teacher) |

- The GA and PSO teachers read the same rounded numbers the LLM sees (`ll.quant`), so they plug straight into DAgger as teachers
- Ordinary text: the same top-1 only 6.8% of the time. This recipe does **not** preserve text (unlike `lunarlander_gate.py` at 99.8%)

```
python ga_teacher.py --gens 300 --pop 128 --episodes 16 --save ga_teacher.npz
python lunarlander_game.py --layer 30 --teacher ga_teacher.npz --save game_L30_named_ga.npz
python draw_mlp.py ga_teacher.npz mlp_weights.html          # see the teacher's weights
```

Diagrams (`.html` + `.png`): `teacher_student` (teacher and student), `ridge_write` (how ridge writes weights),
`layer30_where` (where gate/up/down/x sit), `mlp_weights` (the GA teacher's weights) · overview page: [`../films/index.html`](../films/index.html)

## Lessons

1. **A one-shot edit fails on states it has never seen.** On the teacher's data the formula agrees with the teacher 91%, but when the model flies itself only 7–19%: one small mistake leads where the teacher never went.
2. **DAgger (feedback loop):** the edited model flies → the teacher labels every state it reaches → append to the data → new ridge. Every round is still a single equation: no gradient, no reward.
3. **A single lm_head gets either the game or the text, not both.** Unlike MountainCar, the game needs many directions of h that ordinary text also uses, so a linear edit cannot "switch itself off" on ordinary text.
4. **The teacher is an argmax of 4 linear scores** (`0.05`, `angle_todo`, `hover_todo`, `−angle_todo`), except when the legs touch down and the angle clip at 0.4. With a perfect read of the state, a purely linear formula lands about 9/20.
5. **Information is not lost at any particular layer** (`layer_probe.py`). The model has read the numbers by layers 3–5 (angle R² 0.92, angular velocity 0.86), then they fade slowly to layer 30 (0.86, 0.70). Every layer reads the teacher's decision 92–93%, so moving the edit to another layer to "read more clearly" gains little.

## Files

```
lunarlander_wsp.py        main script (DAgger, --no-controls, --control-weight, --save)
record_replay.py          record one game 4 ways (before / one-shot / after DAgger / teacher) as HTML
replay_template.html      template of the replay page
lunarlander_replay.html   replay page, seed 1000 (5 panels incl. gate) with DAgger and game-vs-text charts
edit_nocontrols.npz       C, e of the first and last round + DAgger log (no controls)
lunarlander_gate.py       gate neurons in the last layer's MLP + DAgger
gate_edit.npz             g, U, D of the gate neurons + log
layer_probe.py            R² of the state from h at every layer
lunarlander_game.py       game only: neurons in any layer (--layer), two layers (--base-edit), --teacher
game_L30_K256.npz         layer-30 edit (30/50)
game_L20_K256.npz         layer-20 edit (33/50)
game_L20_L30.npz          L20 + L30 on top (44/50 on seed 2000, 37/50 on seed 9000)
try_edit.py               try it: watch in a window, measure on any seed, compare text
prompt_formats.py         prompt formats (bare numbers, named values, ...) · prompt_probe.py: which reads best
game_L30_named.npz        layer-30 edit + named-value prompt (35/50)
lunarlander_rl.py         RL by fitted Q from the game score → rl_named.npz (31/50)
lunarlander_rollout.py    RL by rollouts of all 4 actions per state · lunarlander_memory.py: fly, remember the landings (experimental)
ga_teacher.py             GA teacher → ga_teacher.npz (45/50) · pso_teacher.py: PSO teacher → pso_teacher.npz (19/50)
game_L30_named_ga.npz     LLM taught by the GA teacher (41/50, no crashes) · game_L30_named_ga20.npz: 20 rounds (41/50)
raw_baseline.py           same learner fed the numbers directly: the recipe's ceiling
add_replay.py             add players to an existing replay page (stacked edits or the GA teacher)
lunarlander_rl_replay.html, lunarlander_ga_replay.html   replay pages for RL and the GA teacher
draw_mlp.py               draw the weights of a GA/PSO teacher → mlp_weights.html/.png
```
