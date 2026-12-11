# MountainCar explainer animation (37 s)

**English** · [ภาษาไทย](README.th.md)

View at https://claude.ai/artifact/88Qkf5aRvmDnbm3D7pBf2x (currently private to its owner; it can be shared from that page). A standalone copy is `films/mountaincar.html` / `films/mountaincar.mp4`.

This folder is the animation's source, written in HTML/CSS/JS for the Motion player (using `kit.scene`, `kit.score`); it cannot be opened directly as a file.

| File | Contents |
|---|---|
| `scenes.json` | scene order, durations, fonts and a description of each scene |
| `base.css` | colours (4 main colours) and type styles |
| `shared.js` | valley, flag, car and the real car paths (seed 1001 before/after) |
| `scene-*.js` | 7 scenes: hill → stuck → teacher → data → targets → controls → flag |
| `score.js` | music and sound effects |

**From real runs:** the car paths in the stuck, teacher and flag scenes; the numbers 0/10, 10/10, 20/20, 3,000 states, 1,795 positions, 41.4% and 93.7%. The dots in the data scene are simulated with the real MountainCar physics and the same driving as `collect_states` (75% teacher, 25% random).

**Illustrative only:** the score bars in the targets scene (18, 19, 17, M = 22) and the table rows in the data scene are made-up values to explain the idea, not real model logits.

**Terms:**
- **M** is the highest score among non-answer tokens (49,149 of them), computed from the original model; it does not change after the edit because only 3 rows are edited
- **Controls** are not an if-condition inside the model but extra rows in the ridge: h of ordinary text with target 0
