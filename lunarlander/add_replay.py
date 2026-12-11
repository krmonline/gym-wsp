"""Add players to an existing lunarlander_replay.html without re-flying the old ones.

The data of the page is reused as it is; each --extra edit (lunarlander_game.py --save, with its own prompt
format) flies the same seed and is put before the teacher.

  python add_replay.py lunarlander_replay.html named=game_L30_named.npz
  python add_replay.py lunarlander_replay.html rl=game_L30_named.npz+rl_named.npz --only named,rl --out rl_replay.html

An edit path joined with + is applied in order (an RL edit from lunarlander_rl.py --save sits on its base edit).
--only keeps just those players (in that order) and writes to --out.
"""
import argparse
import copy
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
import torch  # noqa: E402
from transformers import AutoModelForCausalLM  # noqa: E402

import lunarlander_game as lgame  # noqa: E402
import lunarlander_wsp as ll  # noqa: E402
from ga_teacher import Teacher  # noqa: E402
from record_replay import PLAIN, episode  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("page")
ap.add_argument("specs", nargs="+", metavar="KEY=EDIT.npz[+EDIT2.npz]")
ap.add_argument("--only", help="comma list of players to keep, in order")
ap.add_argument("--out", help="default: overwrite the page")
args = ap.parse_args()
page, specs = args.page, args.specs
html = open(page).read()
m = re.search(r"const D=(\{.*?\}), KEYS=", html, re.S)
data = json.loads(m.group(1))

name = "HuggingFaceTB/SmolLM2-135M-Instruct"
device = "mps" if torch.backends.mps.is_available() else "cpu"
tok = ll.HFTok(name)
base = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).to(device).eval()
ids = [tok.encode(a)[-1] for a in ll.ACTIONS]
for spec in specs:
    key, path = spec.split("=", 1)
    if "w" in np.load(path).files:                     # a GA teacher (ga_teacher.py --save): flies by itself
        _, frames, score = episode(data["seed"], policy=Teacher(path))
    else:
        model = copy.deepcopy(base)
        for part in path.split("+"):
            model, _ = lgame.apply_edit(model, part)
        fmt = ll.prompt
        _, frames, score = episode(data["seed"], model.to(device).eval(), tok, device, ids, prompt=fmt)
    ll.prompt = PLAIN
    data["runs"][key] = {"frames": frames, "score": score}
    order = [k for k in data["order"] if k not in (key, "teacher")]
    data["order"] = order + [key] + (["teacher"] if "teacher" in data["runs"] else [])
    print(f"{key:8} {len(frames) - 1:4} steps  score {score:7.1f}")

if args.only:
    data["order"] = args.only.split(",")
tmpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "replay_template.html")).read()
out = args.out or page
open(out, "w").write(tmpl.replace("__DATA__", json.dumps(data)))
print("wrote", out)
