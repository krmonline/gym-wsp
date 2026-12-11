# CartPole explainer animation (31 s)

**English** · [ภาษาไทย](README.th.md)

View at https://claude.ai/artifact/RgG2UeG9gwxpPeB1qb4jyA (currently private to its owner; it can be shared from that page). A standalone copy is `films/cartpole.html` / `films/cartpole.mp4`.

This folder is the animation's source, written in HTML/CSS/JS for the Motion player (using `kit.scene`, `kit.score`); it cannot be opened directly as a file.

| File | Contents |
|---|---|
| `scenes.json` | scene order, durations, fonts and a description of each scene |
| `base.css` | colours (4 main colours) and type styles |
| `shared.js` | reused drawings: cart and pole, track, 30-layer model, vector h, lm_head |
| `scene-*.js` | 6 scenes: game → before → teacher → ridge → write → after |
| `score.js` | music and sound effects |

The numbers in the animation come from real runs (27.6 steps, 99.2%, 576, 30 layers, 49,152, 500/500); the drawings are made for explanation.

**Note:** the `write` scene shows `score"1" − score"0" = gain × (a·h + b)`. The full equation also adds the model's own difference `(W₁ − W₀)·h`, which is small compared with gain × (a·h + b); see `experiments/gain.py`.
