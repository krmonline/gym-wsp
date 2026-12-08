"""Record one MountainCar episode before and after the edit (with controls) and write an HTML replay.

Usage (from repo root): python experiments/record_mountaincar.py mountaincar_replay.html [--seed 1001]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import gymnasium as gym  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from transformers import AutoModelForCausalLM  # noqa: E402

import mountaincar_wsp as mc  # noqa: E402
from cartpole_wsp import HFTok, fwd  # noqa: E402


@torch.no_grad()
def episode(model, tok, device, ids, seed):
    env = gym.make("MountainCar-v0")
    o = env.reset(seed=seed)[0]
    traj = [[float(o[0]), float(o[1]), -1]]
    for _ in range(200):
        a = int(fwd(model, tok, [mc.prompt(mc.quant(o))], device).logits[0, -1][ids].argmax())
        o, _, term, trunc, _ = env.step(a)
        traj.append([float(o[0]), float(o[1]), a])
        if term or trunc:
            break
    return traj


p = argparse.ArgumentParser()
p.add_argument("out")
p.add_argument("--seed", type=int, default=1001)
args = p.parse_args()

torch.manual_seed(0)
name = "HuggingFaceTB/SmolLM2-135M-Instruct"
device = "mps" if torch.backends.mps.is_available() else "cpu"
tok = HFTok(name)
base = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).to(device).eval()
ids = [tok.encode(a)[-1] for a in mc.ACTIONS]

before = episode(base, tok, device, ids, args.seed)
print("before:", len(before) - 1, "steps, reached flag:", before[-1][0] >= 0.5)

states = mc.collect_states(3000, seed=0)
y = np.array([mc.expert(q) for q in states])
Hg, Ag, Mg = mc.logits_info(base, tok, [mc.prompt(q) for q in states], device, ids)
target = np.repeat((Mg - 4.0)[:, None], 3, 1)
target[np.arange(len(y)), y] = Mg + 4.0
Hc, _, _ = mc.control_states(base, tok, device, mc.SEEDS[:48])
C, e = mc.fit(Hg, target - Ag, Hc, 1e-3, 1.0)
edited = mc.edit(base, ids, C, e).to(device).eval()

after = episode(edited, tok, device, ids, args.seed)
print("after:", len(after) - 1, "steps, reached flag:", after[-1][0] >= 0.5)

html = open(os.path.join(os.path.dirname(__file__), "mountaincar_replay_template.html")).read()
html = html.replace("__DATA__", json.dumps({"before": before, "after": after})).replace("__SEED__", str(args.seed))
open(args.out, "w").write(html)
print("wrote", args.out)
