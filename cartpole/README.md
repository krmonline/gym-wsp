# CartPole with Weight-Space Programming

**English** · [ภาษาไทย](README.th.md)

A small LLM (SmolLM2-135M-Instruct) plays CartPole **without training**: only 2 rows of `lm_head` (tokens `"0"` and `"1"`) are edited, with a closed-form formula.

Inspired by: [Sparks of Weight-Space Programming](https://rikiyat.github.io/blog/weight-space-programming/) and [wisp](https://github.com/centillex-labs/wisp)

## Run

```bash
cd cartpole
python cartpole_wsp.py --selftest   # check the environment with a tiny random model (a few seconds)
python cartpole_wsp.py              # the real run: before edit → edit → after edit
python ask.py --edit                # type prompts to the model (omit --edit for the original)
```

## Method

```
teacher (K·q > 0) plays → 3,000 states + labels ±1
        ▼
original model reads "0 3 2 10:" → h (576 values after layer 30 + final norm)
        ▼
ridge regression finds a (576), b  so that  a·h + b ≈ label      (2,400 fit / 600 held out)
        ▼
row "1" += a·gain/2,  row "0" −= a·gain/2,  bias ±gain·b/2 + lift
        ▼
logit("1") − logit("0") = (W₁−W₀)·h + gain·(a·h + b)  → > 0 push right
```

- **Teacher:** `0.1x + 0.5v + 5θ + 1ω > 0`, a hand-written linear controller that scores 500/500
- **Threshold 0:** the midpoint of the ±1 labels (labels 0/2 with threshold 1 give identical results)
- **gain 6:** the teacher's formula must outvote the model's own opinion `(W₁−W₀)·h`; the data says ≈4.1 is needed to win 99% of the time
- **lift:** raises "0"/"1" above all 49,150 other tokens

## Results (Apple Silicon, MPS)

| | Before | After |
|---|---|---|
| mean steps (5 episodes, max 500) | 27.6 | **500** |
| top answer is not "0"/"1" | 65% | 0% |
| probe `a·h+b` agrees with teacher (held out) | | 99.2% |
| edited model agrees with teacher (held out, incl. `(W₁−W₀)·h`) | 48.7% | 98.7% |

Speed: one decision takes 11.9 ms on MPS (84 steps/s) and 42 ms on CPU; the ridge solve takes 0.01 s.

## Limitations found

**Editing 2 rows affects every prompt, not just the game** (`experiments/side_effects.py`)

| Prompt | Original | Edited (with lift) | Edited (no lift) |
|---|---|---|---|
| `The capital of Thailand is` | ` Bang` | `0` | `0` |
| `1 + 1 =` | ` ` | `1` | `1` |
| `def add(a, b): return` | ` a` | `1` | `1` |

Cause: a is fitted only on h of prompts like `"0 3 2 10:"`. The h of other text is very different, so `a·h` comes out very large. Possible fixes:
1. Keep a, b outside the model (a probe), don't touch the weights
2. Keep it as a separate patch (2×576 + 2 values) and swap it in
3. Add h of ordinary text as controls in the fit (target `a·h + b ≈ 0`), like the control prompts in `strawberry.wisp`

Other notes
- The model imitates the teacher, so it cannot beat the teacher
- wisp `with_head` does not allow editing the bias; in wisp the effect of lift must be folded into the rows

**Fix 3 was tried in [MountainCar](../mountaincar/README.md):** ordinary text still answers the same 93.7% of the time (41.4% without controls).

## Layout

```
cartpole_wsp.py                 main script
ask.py                          ask the model (a game state or any text)
cartpole_replay.html            before/after animation (episode seed 1000: 44 → 500 steps)
motion/                         source of the explainer animation (see motion/README.md)
experiments/                    run from cartpole/, e.g. python experiments/gain.py
  common.py                     load model, collect 3,000 states, H
  teacher_baselines.py          teacher vs pole-angle only vs random vs always right
  threshold.py                  why threshold 0
  gain.py                       how much gain is needed
  side_effects.py               effect on ordinary text
  record_replay.py              rebuild cartpole_replay.html
```
