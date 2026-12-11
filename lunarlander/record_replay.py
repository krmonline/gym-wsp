"""Record one LunarLander game several ways and write an HTML replay with the DAgger charts.

All players fly the same game (same seed): the unedited model, the first lm_head edit (teacher data
only), the final lm_head DAgger edit, optionally the gate-neuron edit, and the teacher.

Usage (from lunarlander/):
  python lunarlander_wsp.py --no-controls --save edit_nocontrols.npz
  python lunarlander_gate.py --save gate_edit.npz
  python record_replay.py edit_nocontrols.npz lunarlander_replay.html --gate gate_edit.npz [--seed 1000]
"""
import argparse
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gymnasium as gym  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from transformers import AutoModelForCausalLM  # noqa: E402

import lunarlander_gate as lg  # noqa: E402
import lunarlander_wsp as ll  # noqa: E402
import lunarlander_game as lgame  # noqa: E402

PLAIN = ll.prompt


@torch.no_grad()
def episode(seed, model=None, tok=None, device=None, ids=None, policy=None, prompt=None):
    ll.prompt = prompt or PLAIN
    env = gym.make("LunarLander-v3")
    o = env.reset(seed=seed)[0]
    u = env.unwrapped
    world = {"terrain": [[[round(x, 3), round(y, 3)] for x, y in p] for p in u.sky_polys],
             "pad": [u.helipad_x1, u.helipad_x2, u.helipad_y]}
    frames, total = [], 0.0
    while True:
        q = ll.quant(o)
        if policy is not None:
            a = policy(q)
        else:
            a = int(ll.fwd(model, tok, [ll.prompt(q)], device).logits[0, -1][ids].argmax())
        p = u.lander.position
        frames.append([round(p.x, 3), round(p.y, 3), round(u.lander.angle, 3), int(o[6]), int(o[7]), a, round(total, 1)])
        o, r, term, trunc, _ = env.step(a)
        total += r
        if term or trunc:
            p = u.lander.position
            frames.append([round(p.x, 3), round(p.y, 3), round(u.lander.angle, 3), int(o[6]), int(o[7]), -1, round(total, 1)])
            return world, frames, round(total, 1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("edits")
    p.add_argument("out")
    p.add_argument("--seed", type=int, default=None, help="default: first eval game the final edit solved")
    p.add_argument("--gate", help="also fly the gate-neuron edit from lunarlander_gate.py --save")
    p.add_argument("--extra", action="append", default=[], metavar="KEY=EDIT.npz",
                   help="also fly a lunarlander_game.py --save edit (with its own prompt format); repeatable")
    args = p.parse_args()

    E = np.load(args.edits)
    log = json.loads(str(E["log"]))
    seed = args.seed if args.seed is not None else 1000 + int(np.flatnonzero(E["eval"] >= 200)[0])

    torch.manual_seed(0)
    name = "HuggingFaceTB/SmolLM2-135M-Instruct"
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = ll.HFTok(name)
    base = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).to(device).eval()
    ids = [tok.encode(a)[-1] for a in ll.ACTIONS]
    first = ll.edit(copy.deepcopy(base), ids, E["C0"], E["e0"]).to(device).eval()
    final = ll.edit(copy.deepcopy(base), ids, E["C"], E["e"]).to(device).eval()
    players = [("before", {"model": base}), ("first", {"model": first}), ("final", {"model": final})]
    if args.gate:
        players.append(("gate", {"model": lg.load(args.gate, base)}))
    for spec in args.extra:
        key, path = spec.split("=", 1)
        m, _ = lgame.apply_edit(copy.deepcopy(base), path)
        players.append((key, {"model": m.to(device).eval(), "prompt": ll.prompt}))
        ll.prompt = PLAIN
    players.append(("teacher", {"policy": ll.expert}))

    runs = {}
    for key, kw in players:
        world, frames, score = episode(seed, tok=tok, device=device, ids=ids, **kw)
        runs[key] = {"frames": frames, "score": score}
        print(f"{key:8} {len(frames) - 1:4} steps  score {score:7.1f}")

    data = {"order": [k for k, _ in players], "seed": seed, "world": world, "runs": runs, "log": log,
            "eval": {"solved": int((E["eval"] >= 200).sum()), "games": len(E["eval"]), "score": float(E["eval"].mean())}}
    if args.gate:
        G = np.load(args.gate)
        data["gate_eval"] = {"solved": int((G["eval"] >= 200).sum()), "games": len(G["eval"])}
    html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "replay_template.html")).read()
    open(args.out, "w").write(html.replace("__DATA__", json.dumps(data)))
    print("wrote", args.out, "seed", seed)


if __name__ == "__main__":
    main()
