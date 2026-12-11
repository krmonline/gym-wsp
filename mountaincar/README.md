# MountainCar: 3 actions, and ordinary text kept intact

**English** · [ภาษาไทย](../docs/th/mountaincar.md)

Follows [CartPole](../cartpole/README.md) with the same model (SmolLM2-135M-Instruct), again editing only rows of `lm_head`.

```bash
cd mountaincar
python mountaincar_wsp.py                      # compare without / with controls (~90 s)
python mountaincar_wsp.py --control-weight 10
python record_replay.py mountaincar_replay.html --seed 1001   # rebuild the animation page
```

What changed from CartPole
1. **3 actions** (`"0"` left, `"1"` no push, `"2"` right). For every teacher state the target is: the teacher's token scores `margin` above the best other token, and the other actions sit below by `margin`. One ridge solve maps h to the change needed for all 3 tokens (C: 576×3, e: 3). This mirrors `strawberry.wisp` and needs no separate lift or gain.
2. **Controls:** h of ordinary text is added to the same fit with a "do not change" target (= 0). The model writes this text itself from varied seed prompts; 48 seeds (1,795 positions) are used as controls and 16 more seeds (558 positions) are held out for measurement.

Teacher: push in the direction of the velocity (`v > 0` → right). It reaches the flag 20/20; random and always-right never do.

| | Flag (10 runs) | Held-out states agree with teacher | Held-out ordinary text: same top-1 | Mean KL |
|---|---|---|---|---|
| Before | 0/10 | | 100% | 0 |
| Edit, no controls | 10/10 | 100% | 41.4% | 3.50 |
| **Edit, with controls** | **10/10** | **100%** | **93.7%** | **0.062** |
| Edit, control weight 10 | 10/10 | 98.0% | 94.8% | 0.031 |

- No controls: `1 + 1 =` → `2` and `There are 10` → `2`
- With controls: both answer exactly as the original model
- With controls, every run takes the same number of steps as the teacher (a perfect imitation)
- Weight 10 reaches the flag faster than the teacher (113–124 vs 105–170 steps) because it misses 2% of the imitation and that happens to help — not because it is smarter

Controls do not guarantee every kind of text; they only cover text close to the seeds used.

## Layout

```
mountaincar_wsp.py              main script
mountaincar_replay.html         before/after animation (seed 1001: times out at 200 steps → flag at step 105)
record_replay.py                rebuild the animation page (any seed)
replay_template.html            template of the animation page
                                explainer animation: ../films/mountaincar.html (source ../films/src/mountaincar/)
```
