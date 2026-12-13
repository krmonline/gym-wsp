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
| LunarLander + CartPole in one model | 4 + 2 | layer-30 MLP: one gated expert per game, routed by a `[game]` tag | 0/10, 9 steps | **lunar 40/50 · CartPole 50/50** | ✓ 97.1% (last token 100%) | [MoE](#mixture-of-experts-two-games-in-one-model) |

**Everything in one page: [`films/index.html`](films/index.html)** — open it in a browser. It links 5 explainer animations (with MP4),
5 replay pages from real games (with MP4), 4 explanatory diagrams and the main results table. The slide deck is in Thai; Thai copies of everything are in [`docs/th/`](docs/th/index.html).

- Animations: source in `films/src/<film>/`, rebuild with `python films/build.py` (also writes the index page)
- Animation MP4: `python films/render.py <film>` · replay MP4: `python films/render_replay.py <game or .html>` (needs playwright + ffmpeg)

## Repository layout

```
cartpole/        CartPole: script, experiments/, replay page
mountaincar/     MountainCar: script, replay page
lunarlander/     LunarLander: scripts, saved edits (*.npz) and logs, replay pages, diagrams
moe/             mixture of experts: router probe, two experts in one model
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

## Mixture of experts: two games in one model

Each game gets its own block of neurons in layer 30 (an expert) behind its own gate (a router):
`neuron = SiLU(g_game·x) × (u·x)`. Film: [`films/moe.html`](films/moe.html) ([MP4](films/moe.mp4)).

**See it yourself** (local web page, runs on CPU, no GPU needed):

```
pip install torch transformers "gymnasium[box2d]" gradio
python moe/demo.py          # opens http://127.0.0.1:7860
```

It loads the original SmolLM2-135M-Instruct and appends the saved neurons (`moe/combo_pcs16_b2.npz`, 3.6 MB). Tabs:
**Play** (watch it land or balance live, with both gates on screen; remove the tag or an expert and it fails),
**Text** (type anything: original vs edited, side by side, plus every gate's value),
**Proof** (1,536 → 1,798 neurons in layer 30; all 272 original weight matrices bit-for-bit identical).

**Where the experts sit.** One model, not several: the new neurons are appended to the MLP of layer 30 (the last layer).
Nothing else in the model changes.

```
layer 30 MLP   down( SiLU(gate·x) × (up·x) )
  original      1,536 neurons                         unchanged
  + lunar           4 gated linear neurons (+256 random SiLU in the combo run)   gate g_lunar
  + cartpole        2 gated linear neurons                                       gate g_cartpole
  = 1,542 neurons (1,798 in the combo run)
```

- x is the MLP's input at the last token. Each expert's gate g reads the tag: about +16 on its own game, far below 0 on everything else,
  so on a `[cartpole]` prompt only the CartPole neurons fire, and on ordinary text none do.
- Each neuron writes along a down_proj column that moves only its game's action tokens (`0`–`3` for lunar, `0`/`1` for CartPole),
  through the final RMSNorm and lm_head.
- Layer 30 is the last layer, so an expert's output never reaches another expert's input x: they cannot disturb each other.
- MountainCar is not an expert yet. Its router separates (margin +10.2), and a third block would be added the same way.
- The earlier CartPole and MountainCar edits (rows of lm_head, no gate) are separate experiments, not part of this model.

**1. Router** (`moe/router_probe.py`): a ridge direction per game, tested on unseen phrasings and 5,038 unseen ordinary texts.
Margin = lowest score of the game − highest score of anything else.

| How the prompt names the game | Lunar | CartPole | MountainCar |
|---|---|---|---|
| free sentence (`this is the lunar lander game.`) | +6.96 | −4.60 | +0.11 |
| **fixed tag** (`[lunar] x=3 y=28 …:`) | **+10.11** | **+8.41** | **+10.23** |

A free sentence lets about 1 in 1,000 texts through; hard-negative mining does not help. A fixed tag separates cleanly (0% of text opens a gate).

**2. Two experts together** (`moe/two_experts.py`): a lunar expert and a CartPole expert in the same MLP, each fit with ridge + DAgger.

| | Lunar (landed) | CartPole (500 steps) |
|---|---|---|
| base model | 0/10 | 0/10 |
| its own expert only | 30/50 | 50/50 |
| **both experts installed** | **30/50** | **50/50** |
| both, prompt without the tag | 0/10 | 0/10 |

Layer 30 is the last layer, so one expert never changes what the other reads; the other expert moves the action logits by < 0.013.
SiLU is not 0 below 0: with the game's gate median at 8 the closest texts sat at −1.3 and 0.62% of texts changed their last token.
At 16 (`--level`, now the default) none changed.

**3. Gate + the game-only recipe** (`--neurons 256`): 256 random SiLU neurons, taught by the GA teacher. At first they fired on text too
(text kept 59%). Three fixes keep them shut outside the game:

- a bias: one direction c gives c·x ≈ 1 ± 0.02 on every prompt (the MLP has none of its own)
- the random neurons read only the top 16 principal directions of the game data (their swing on text drops from 173 to 45)
- `β·(g·x − 16)` is added to their gate: ~0 on the game, far below 0 on text

| LunarLander, 50 fresh games (seeds 9000+) | Landed | Ordinary text same top-1 |
|---|---|---|
| GA teacher | 45/50 | – |
| game-only recipe, no gate | 41/50 | 6.8% |
| **gate + 256 random neurons** (CartPole expert beside it: 50/50) | **40/50** | **97.1%** (last token of 5,038 texts: 100%) |

One seed per setup; earlier runs swing about ±5 games.

```
python moe/router_probe.py --gen 8000 --kv 2000 --tag
python moe/two_experts.py --save moe/two_experts.npz                       # gated linear experts (~12 min)
python moe/two_experts.py --neurons 256 --pcs 16 --beta 2 --teacher lunarlander/ga_teacher.npz \
       --rounds 12 --train-games 32 --eval-seed 9000 --save moe/combo_pcs16_b2.npz   # ~1 h
```

## Next

- MoE: find where the remaining 2.9% text change comes from (positions inside a text), more seeds, add MountainCar as a third expert
- Find where to edit with gradient attribution or by switching off half the neurons at a time (group testing)

## Credits

- **Ajarn Chanwit Kaewkasi** — [Wisp: a language for Weight Space Programming](https://github.com/centillex-labs/wisp). The approach in this repo (closed-form weight edits, control prompts as in `strawberry.wisp`) follows Ajarn Chanwit's work and teaching.
- Model: [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) (Hugging Face) · games: [Gymnasium](https://gymnasium.farama.org/) (Farama Foundation)
