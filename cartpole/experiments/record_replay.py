"""Record CartPole trajectories before/after the lm_head edit and write an HTML replay.
Usage (from cartpole/): python experiments/record_replay.py cartpole_replay.html"""
import json, sys
import os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np, torch, gymnasium as gym
import cartpole_wsp as c
from transformers import AutoModelForCausalLM

SEED = 1000


@torch.no_grad()
def episode(model, tok, device, t0, t1, max_steps=500):
    env = gym.make("CartPole-v1")
    o = env.reset(seed=SEED)[0]
    traj = [[float(o[0]), float(o[2]), -1]]
    for _ in range(max_steps):
        lg = c.fwd(model, tok, [c.prompt(c.quant(o))], device).logits[0, -1]
        a = int(lg[t1] > lg[t0])
        o, _, term, trunc, _ = env.step(a)
        traj.append([float(o[0]), float(o[2]), a])
        if term or trunc:
            break
    return traj


torch.manual_seed(0)
name = "HuggingFaceTB/SmolLM2-135M-Instruct"
device = "mps" if torch.backends.mps.is_available() else "cpu"
tok = c.HFTok(name)
model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).to(device).eval()
t0, t1 = tok.encode("0")[-1], tok.encode("1")[-1]

before = episode(model, tok, device, t0, t1)
print("before:", len(before) - 1, "steps")

states = c.collect_states(3000, seed=0)
y = np.array([1.0 if c.expert(q) else -1.0 for q in states])
H = c.hidden_states(model, tok, [c.prompt(q) for q in states], device)
a, b = c.ridge(H, y, 1e-3)
W = model.get_output_embeddings().weight.detach().float().cpu().numpy()
L = H @ W.T
mask = np.ones(L.shape[1], bool); mask[[t0, t1]] = False
gap = L[:, mask].max(1) - np.maximum(L[:, t0], L[:, t1])
gain = 6.0
c.edit_lm_head(model, t0, t1, a, b, gain, float(np.percentile(gap, 99)) + 2.0 + gain)
model.to(device).eval()

after = episode(model, tok, device, t0, t1)
print("after:", len(after) - 1, "steps")

html = open(os.path.join(os.path.dirname(__file__), "replay_template.html")).read()
open(sys.argv[1], "w").write(html.replace("__DATA__", json.dumps({"before": before, "after": after})))
print("wrote", sys.argv[1])
