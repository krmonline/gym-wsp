# gym-wsp: an LLM plays Gymnasium games through Weight-Space Programming

**English** · [ภาษาไทย](docs/th/README.md)

A small LLM (SmolLM2-135M-Instruct) plays [Gymnasium](https://gymnasium.farama.org/) games **without gradient training**. Weights are written with a closed-form formula (ridge regression) so that the model imitates a "teacher": for the easy games a few rows of `lm_head` are edited; for LunarLander **neurons are added** to the MLP of layer 30 (the original weights are not touched).

Inspired by: [wisp](https://github.com/centillex-labs/wisp) by Ajarn Chanwit Kaewkasi (see [Credits](#credits)).

## Games so far

| Game | actions | What is written | Before | After | Ordinary text unchanged | Details |
|---|---|---|---|---|---|---|
| CartPole-v1 | 2 | 2 rows of lm_head + bias | 27.6 steps | **500/500** | ❌ every tested prompt broken | [cartpole/](cartpole/README.md) |
| MountainCar-v0 | 3 | 3 rows of lm_head + bias | flag 0/10 | **flag 10/10** | ✓ 93.7% (with controls) | [mountaincar/](mountaincar/README.md) |
| LunarLander-v3 | 4 | layer-30 MLP +4 gate neurons, DAgger | landed 0/20 | **landed 14/20** (50 fresh games: 21/50) | ✓ 99.8% | [lunarlander/](lunarlander/README.md) |
| LunarLander-v3 (game only) | 4 | layer-30 MLP +260 neurons, named-value prompt, DAgger with a GA teacher | 0/50 | **41/50**, no crashes (GA teacher 45/50) | ❌ 6.8% | [lunarlander/](lunarlander/README.md#named-prompt-rl-and-a-ga-teacher) |

**Everything in one page: [`films/index.html`](films/index.html)** — open it in a browser. It links the slide deck, 4 explainer animations (with MP4),
5 replay pages from real games (with MP4), 4 explanatory diagrams and the main results table. The slide deck is in Thai; Thai copies of everything are in [`docs/th/`](docs/th/index.html).

- Animations: source in `films/src/<film>/`, rebuild with `python films/build.py` (also writes the index page)
- Animation MP4: `python films/render.py <film>` · replay MP4: `python films/render_replay.py <game or .html>` (needs playwright + ffmpeg)

## Repository layout

```
cartpole/        CartPole: script, experiments/, replay page
mountaincar/     MountainCar: script, replay page
lunarlander/     LunarLander: scripts, saved edits (*.npz) and logs, replay pages, diagrams
moe/             per-game router probe (mixture-of-experts idea)
films/           overview page (index.html), animations and MP4s; films/src = animation source
architecture.html  SmolLM2-135M architecture and where the edits sit
docs/th/         Thai versions of the READMEs, animations, replays and diagrams
```

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Each game runs from its own folder; see the commands in that folder's README.

## Lessons

1. **h already holds the game state.** A linear readout recovers it 99–100%. Writing weights only opens a path for that information to come out as an answer.
2. **A small edit is not a small effect.** CartPole edits only 2 rows, yet every tested ordinary prompt breaks.
3. **Controls from ordinary text help a lot.** In MountainCar the game still wins every time and ordinary text comes back almost unchanged.
4. **The model imitates the teacher, so it cannot beat the teacher.**
5. **Harder games need a feedback loop.** A one-shot LunarLander edit crashes every game; the model has to fly itself while the teacher labels the states it reaches (DAgger).
6. **Gate neurons solve what lm_head cannot.** lm_head is linear, so it trades game for text; the SiLU in the MLP can "switch on only for game prompts", so both are kept.
7. **The teacher is the student's ceiling.** Moving from the heuristic teacher (43/50) to a GA teacher (45/50) lifts the student from 35 to 41 with no crashes. RL from the game score alone did not help (35 → 31).
8. **Naming the values in the prompt helps the model read.** `x=3 y=28 …` beats bare numbers (25 → 35 of 50).

## Per-game MoE (early experiment)

Idea: each game gets its own block of neurons (an expert) and a router that reads from the prompt which game it is.
`moe/router_probe.py` fits a router direction per game with ridge and measures whether it separates on phrasings it has never seen.

```
python moe/router_probe.py --gen 2000 --kv 1000   # add 2,000 ordinary texts + 1,000 key=value records as negatives
```

Latest result (layer 30): the games always separate clearly from each other (gap 7–14), but not yet well enough from ordinary text:
lunar margin +4.58, CartPole +0.49, MountainCar −2.30 (fooled by a text about password rules).

## Next

- MoE: routers must first separate from ordinary text, then build a CartPole expert that coexists with the lunar one
- LunarLander: combine text preservation (the gate approach) with the game-only recipe
- Find where to edit with gradient attribution or by switching off half the neurons at a time (group testing)

## Credits

- **Ajarn Chanwit Kaewkasi** — [Wisp: a language for Weight Space Programming](https://github.com/centillex-labs/wisp). The approach in this repo (closed-form weight edits, control prompts as in `strawberry.wisp`) follows Ajarn Chanwit's work and teaching.
- Model: [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) (Hugging Face) · games: [Gymnasium](https://gymnasium.farama.org/) (Farama Foundation)
