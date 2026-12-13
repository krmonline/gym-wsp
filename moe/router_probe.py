#!/usr/bin/env python3
"""Can a gate route by game? Measure it before building experts (a hand-built mixture of experts).

Each prompt = a free sentence saying which game it is + the state as name=value, e.g.
  "นี่คือเกมลูน่า x=3 y=28 vx=-5 vy=-12 angle=1 spin=0 left=0 right=0:"
x = input of layer 30's MLP at the last token (as the experts would read it).

For each game a router direction g_c is fitted (ridge, no intercept: the MLP has no bias) on HALF the
intro phrasings and half the ordinary texts; it is then tested on the OTHER phrasings, unseen ordinary texts
and "tricky" texts (numbers, coordinates, other games, the game named without values).
A router works if every test prompt of its game scores above every other test prompt: margin > 0.

  python moe/router_probe.py            # also: --layer 20, --no-intro (values only, no sentence)
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lunarlander"))

import gymnasium as gym  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from transformers import AutoModelForCausalLM  # noqa: E402

import lunarlander_wsp as ll  # noqa: E402
from lunarlander_game import Hooks  # noqa: E402

INTRO = {
    "lunar": ["นี่คือเกมลูน่า", "this is the lunar lander game.", "เกมยานลงจอดบนดวงจันทร์", "LunarLander state:",
              "ยานกำลังลงจอด", "Lunar landing game, current state:", "เกม lunar lander", "land the spaceship on the pad."],
    "cartpole": ["นี่คือเกมคาร์ทโพล", "this is the cartpole game.", "เกมทรงไม้บนรถเข็น", "CartPole state:",
                 "เกมเสาบนรถ", "Balance the pole on the cart, state:", "เกม cart pole", "keep the pole upright."],
    "mountain": ["นี่คือเกมรถขึ้นเขา", "this is the mountain car game.", "เกมรถปีนภูเขา", "MountainCar state:",
                 "รถต้องขึ้นถึงธง", "Mountain car game, current state:", "เกม mountain car", "drive the car up the hill."],
}
# Extra phrasings used for training only (the 4 test phrasings above stay unseen).
EXTRA = {
    "lunar": ["ยานอวกาศลงจอดบนแท่น", "Lander status:", "lunar lander, decide the engine:", "ควบคุมยานลงจอด",
              "spaceship landing, state:", "เกมลงจอด สถานะ", "LunarLander-v3 observation:", "the lander is descending."],
    "cartpole": ["ทรงเสาไม่ให้ล้ม", "CartPole-v1 observation:", "pole balancing, state:", "รถเข็นกับเสา สถานะ",
                 "cart and pole:", "เกมทรงตัวเสา", "inverted pendulum on a cart:", "the pole must not fall."],
    "mountain": ["รถติดอยู่ในหุบเขา", "MountainCar-v0 observation:", "car in the valley, state:", "ขับรถขึ้นเนินไปที่ธง",
                 "reach the flag on the hill:", "เกมรถขึ้นภูเขา สถานะ", "the car must reach the flag.", "รถต้องเร่งขึ้นเขา"],
}
NAMES = {"lunar": ["x", "y", "vx", "vy", "angle", "spin", "left", "right"],
         "cartpole": ["pos", "vel", "angle", "spin"],
         "mountain": ["pos", "vel"]}
ENVS = {"lunar": "LunarLander-v3", "cartpole": "CartPole-v1", "mountain": "MountainCar-v0"}
SCALES = {"lunar": [20] * 6 + [1, 1], "cartpole": [20, 20, 100, 20], "mountain": [100, 1000]}

TEXT_EXTRA = [
    "สวัสดีครับ วันนี้อากาศดีมาก", "กรุงเทพมหานครเป็นเมืองหลวงของประเทศไทย", "ฉันชอบกินข้าวมันไก่",
    "การประชุมเลื่อนไปวันพฤหัส", "หนังสือเล่มนี้สนุกมาก", "Please send me the report by Friday.",
    "The recipe needs two cups of flour.", "My cat sleeps all day.", "We walked along the river at sunset.",
    "The museum opens at nine.", "She plays the violin beautifully.", "The train was late again.",
]
TRICKY = [
    "x=3 y=28 z=5", "The point is at x=12, y=-4.", "price=120 qty=3 total=360:", "temperature=31 humidity=70:",
    "lat=13.75 lon=100.5", "score 3 28 -5 -12 1 0 0 0", "Let's play chess: e4 e5 Nf3", "The game ended 2-1.",
    "Apollo 11 landed on the moon in 1969.", "นี่คือเกมหมากรุก", "เกมฟุตบอลเมื่อคืนสนุกมาก", "a=1 b=2 c=3 d=4:",
    "Lunar eclipse tonight at 9 pm.", "The car drove up the mountain road.", "Poles are used in pole vault.",
    "row 1: 3, 28, -5, -12",
]


KEYS = ["price", "qty", "temp", "id", "age", "lat", "lon", "speed", "page", "row", "col", "x", "y", "z", "a", "b",
        "score", "level", "hp", "mana", "gold", "time", "dist", "count", "w", "h", "r", "g", "volt", "amp"]


def kv_texts(n, seed):
    """Hard negatives: key=value records that are NOT one of the games (may reuse game-like names)."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        ks = rng.choice(KEYS, size=int(rng.integers(2, 9)), replace=False)
        rec = " ".join(f"{k}={int(rng.integers(-300, 300))}" for k in ks) + (":" if rng.random() < .5 else "")
        out.append(rec if rng.random() < .5 else f"{rng.choice(['record', 'ข้อมูล', 'sensor', 'order', 'row'])} {rec}")
    return out


@torch.no_grad()
def gen_texts(model, tok, device, n, seed):
    """Ordinary text the model itself writes from varied starts, cut at a random length."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"gen_texts_{n}_{seed}.txt")
    if os.path.exists(path):
        return open(path).read().split("\n<|sep|>\n")
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    starts = ll.SEEDS + TEXT_EXTRA
    out = []
    while len(out) < n:
        batch = [starts[int(i)] for i in rng.integers(len(starts), size=32)]
        ids, mask = tok.batch(batch, device)
        g = model.generate(input_ids=ids, attention_mask=mask, do_sample=True, temperature=1.0, top_p=.95,
                           max_new_tokens=40, pad_token_id=tok.t.pad_token_id)
        for row in g:
            t = tok.t.decode(row, skip_special_tokens=True).strip()
            t = t[: int(rng.integers(15, max(16, len(t) + 1)))].strip()
            if t:
                out.append(t)
    out = out[:n]
    open(path, "w").write("\n<|sep|>\n".join(out))
    return out


def states(game, n, seed):
    env, rng, out = gym.make(ENVS[game]), np.random.default_rng(seed), []
    o = env.reset(seed=seed)[0]
    while len(out) < n:
        out.append([int(round(float(v) * s)) for v, s in zip(o, SCALES[game])])
        o, _, term, trunc, _ = env.step(int(rng.integers(env.action_space.n)))
        if term or trunc:
            o = env.reset(seed=int(rng.integers(1 << 30)))[0]
    return out


def prompt(game, intro, q):
    vals = " ".join(f"{k}={v}" for k, v in zip(NAMES[game], q)) + ":"
    return (intro + " " + vals) if intro else vals


@torch.no_grad()
def xs(model, hooks, tok, device, texts, bs=64):
    out = []
    for i in range(0, len(texts), bs):
        ll.fwd(model, tok, texts[i:i + bs], device)
        out.append(hooks.x[:, -1].float().cpu())
    return torch.cat(out).double().numpy()


def fit(P, N, mine=0, boost=10.0):
    """Ridge to +1 / -1. With mine > 0: refit that many times, each time giving extra weight to the
    negatives that still score high (hard-negative mining, a cheap step toward a max-margin gate)."""
    Z = np.vstack([P, N])
    lab = np.r_[np.ones(len(P)), -np.ones(len(N))]
    wt = np.ones(len(Z))
    for _ in range(mine + 1):
        A = (Z * wt[:, None]).T @ Z
        w = np.linalg.solve(A + 1e-2 * np.trace(A) / A.shape[0] * np.eye(A.shape[0]), (Z * wt[:, None]).T @ lab)
        s = Z @ w
        lo = np.quantile(s[:len(P)], 0.05)                       # the low end of the game's scores
        hard = np.where(s[len(P):] > 0.5 * lo)[0] + len(P)       # negatives above half of that
        wt[hard] *= boost
    return w


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--layer", type=int, default=30)
    p.add_argument("--per", type=int, default=40, help="states per (game, phrasing)")
    p.add_argument("--no-intro", action="store_true", help="values only, no sentence naming the game")
    p.add_argument("--gen", type=int, default=0, help="add this many model-written ordinary texts")
    p.add_argument("--kv", type=int, default=0, help="add this many key=value records that are not a game")
    p.add_argument("--tag", action="store_true", help="declare the game with a fixed tag, e.g. [cartpole], instead of a sentence")
    p.add_argument("--extra", action="store_true", help="also train on 8 extra phrasings per game")
    p.add_argument("--mine", type=int, default=0, help="hard-negative mining rounds")
    args = p.parse_args()

    torch.manual_seed(0)
    name = "HuggingFaceTB/SmolLM2-135M-Instruct"
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = ll.HFTok(name)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32).to(device).eval()
    hooks = Hooks(model, args.layer - 1)

    if args.tag:
        for g in INTRO:
            INTRO[g] = [f"[{g}]"] * 8
    X = {}
    for g in INTRO:
        S = states(g, args.per * len(INTRO[g]), seed=1)
        for half in ("train", "test"):
            idx = range(0, 4) if half == "train" else range(4, 8)
            texts = [prompt(g, None if args.no_intro else INTRO[g][j], S[j * args.per + i]) for j in idx for i in range(args.per)]
            if half == "train" and args.extra and not args.no_intro:
                S2 = states(g, args.per * len(EXTRA[g]), seed=4)
                texts += [prompt(g, EXTRA[g][j], S2[j * args.per + i]) for j in range(len(EXTRA[g])) for i in range(args.per)]
            X[g, half] = xs(model, hooks, tok, device, texts)
    text = ll.SEEDS + TEXT_EXTRA + kv_texts(args.kv, seed=2)
    if args.gen:
        text += gen_texts(model, tok, device, args.gen, seed=3)
    rng = np.random.default_rng(0)
    perm = rng.permutation(len(text))
    X["text", "train"] = xs(model, hooks, tok, device, [text[i] for i in perm[::2]])
    X["text", "test"] = xs(model, hooks, tok, device, [text[i] for i in perm[1::2]])
    X["tricky", "test"] = xs(model, hooks, tok, device, TRICKY)

    mode = "values only" if args.no_intro else "sentence + values"
    print(f"layer {args.layer} · {mode} · {args.per} states per phrasing · train phrasings 1-4, test phrasings 5-8")
    print(f"ordinary texts: {len(perm[::2])} train / {len(perm[1::2])} test · tricky: {len(TRICKY)} (test only)\n")
    games = list(INTRO)
    allok = True
    for g in games:
        P = X[g, "train"]
        N = np.vstack([X[o, "train"] for o in games if o != g] + [X["text", "train"]])
        w = fit(P, N, args.mine)
        w *= 8.0 / np.median(P @ w)                      # same scale as the existing gate: median game = 8
        pos = X[g, "test"] @ w
        negs = {o: X[o, "test"] @ w for o in games if o != g}
        negs["text"], negs["tricky"] = X["text", "test"] @ w, X["tricky", "test"] @ w
        top = max(v.max() for v in negs.values())
        margin = pos.min() - top
        allok &= margin > 0
        parts = "  ".join(f"{k} max {v.max():6.2f}" for k, v in negs.items())
        opens = {k: float((v > 2).mean()) for k, v in negs.items() if k in ("text", "tricky")}
        print(f"router {g:9}: own game min {pos.min():6.2f} (median {np.median(pos):5.2f})  |  {parts}  |  margin {margin:+.2f}"
              f"  |  gate open (>2): text {opens['text']:.1%} tricky {opens['tricky']:.1%}")
        per = pos.reshape(4, -1)
        print("   own game by test phrasing: " + "  ".join(f"{INTRO[g][4 + j]!r} min {per[j].min():.2f} med {np.median(per[j]):.2f}"
                                                   for j in range(4)) if not args.no_intro else "")
        worst = max(negs, key=lambda k: negs[k].max())
        if worst == "tricky":
            print(f"   closest outsider: {TRICKY[int(np.argmax(negs['tricky']))]!r}")
        if worst == "text":
            print(f"   closest outsider: {text[perm[1::2][int(np.argmax(negs['text']))]]!r}")
    print("\nall routers separate cleanly on unseen phrasings" if allok else "\nsome router overlaps: see margins < 0")


if __name__ == "__main__":
    main()
