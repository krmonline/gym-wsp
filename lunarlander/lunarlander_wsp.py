#!/usr/bin/env python3
"""LunarLander with weight-space programming: 8 numbers in, 4 action tokens out, no training.

Same method as ../mountaincar/mountaincar_wsp.py (per-token targets relative to the best
non-action token, one weighted ridge fit, control text with target 0), on a harder game:

  - 8 state values (x, y, vx, vy, angle, angular speed, left leg, right leg), each quantised
    to a small integer, written as one line of text.
  - 4 actions: "0" nothing, "1" left engine, "2" main engine, "3" right engine.
  - The teacher is gymnasium's own heuristic lander: if/else on two PD-style errors, so the
    answer is not a linear function of the state. The question is whether a linear readout
    of the model's hidden state can still follow it.

  python lunarlander_wsp.py                     # before / no controls / with controls
  python lunarlander_wsp.py --samples 20000 --episodes 20
"""
import argparse
import copy
import json
import time

import gymnasium as gym
import numpy as np
import torch
from gymnasium.envs.box2d.lunar_lander import heuristic
from transformers import AutoModelForCausalLM


class HFTok:
    def __init__(self, name):
        from transformers import AutoTokenizer
        self.t = AutoTokenizer.from_pretrained(name)
        self.t.padding_side = "left"
        if self.t.pad_token is None:
            self.t.pad_token = self.t.eos_token

    def encode(self, s, add_special_tokens=False):
        return self.t.encode(s, add_special_tokens=add_special_tokens)

    def batch(self, texts, device):
        b = self.t(texts, return_tensors="pt", padding=True)
        return b["input_ids"].to(device), b["attention_mask"].to(device)


def fwd(model, tok, texts, device, hidden=False):
    ids, mask = tok.batch(texts, device)
    pos = (mask.cumsum(-1) - 1).clamp(min=0)        # same positions with or without padding
    return model(input_ids=ids, attention_mask=mask, position_ids=pos, output_hidden_states=hidden)


ACTIONS = ["0", "1", "2", "3"]     # nothing, left engine, main engine, right engine
SCALE = 20                         # 0.05 per step: the teacher still scores ~266 on these values
_ENV = gym.make("LunarLander-v3")  # heuristic() only reads env.unwrapped.continuous


def quant(o):
    return [int(round(float(v) * SCALE)) for v in o[:6]] + [int(o[6]), int(o[7])]


def prompt(q):
    return " ".join(str(v) for v in q) + ":"


def expert(q):
    """gymnasium's heuristic lander, run on the same rounded numbers the model sees."""
    s = np.array(q[:6], dtype=np.float64) / SCALE
    return int(heuristic(_ENV, np.concatenate([s, q[6:]])))


SEEDS = [
    "The capital of Thailand is", "My favourite food is", "Once upon a time, a fox",
    "The weather today is", "In 1969, astronauts", "To make a cup of tea,", "The stock market fell because",
    "Photosynthesis is the process", "A good night's sleep", "The meeting is scheduled for",
    "Dear customer, thank you for", "The recipe calls for 2 cups of", "Python is a programming language that",
    "def add(a, b):\n    return", "for i in range(10):\n    print(", "SELECT name FROM users WHERE",
    "1 + 1 =", "The answer to 12 x 12 is", "There are 10", "My phone number ends in",
    "In 2024 the population was", "Chapter 3: The Return", "Q: What is the boiling point of water?\nA:",
    "The quick brown fox", "Translate to French: Good morning ->", "Bangkok is famous for",
    "The best way to learn guitar is", "Error 404 means", "The train leaves at 7", "She opened the door and",
    "Machine learning models are trained", "The mitochondria is", "Our team won the game by",
    "Step 1: Preheat the oven to", "The price of the ticket is $", "He was born on March",
    "สวัสดีครับ วันนี้", "ประเทศไทยมี", "A list of fruits: apple, banana,", "The ratio 3:4 means",
    "Version 2.0 adds", "The score was 2 to", "import numpy as np\nx = np.", "<html>\n<body>\n<h1>",
    "The patient reported", "According to the report,", "The sum of 7 and 5 is", "Room 101 is on the",
    "The highest mountain is", "Tips for saving money:", "Water freezes at 0", "The year 2000 was",
    "My password must contain", "In chess, the knight", "The elevator stopped at floor",
    "Breaking news:", "The first rule of", "Coordinates: 13.7 N,", "He scored 3 goals in",
    "The library opens at 9", "Love is", "The function returns 0 if", "Binary 1010 equals",
    "The temperature dropped to -5",
]


def logits_info(model, tok, texts, device, ids, bs=64):
    """Final hidden states, the action-token logits, and the best non-action logit."""
    H, A, M = [], [], []
    with torch.no_grad():
        for i in range(0, len(texts), bs):
            out = fwd(model, tok, texts[i:i + bs], device, hidden=True)
            lg = out.logits[:, -1].float()
            H.append(out.hidden_states[-1][:, -1].float().cpu())
            A.append(lg[:, ids].cpu())
            lg[:, ids] = -1e9
            M.append(lg.max(-1).values.cpu())
    return torch.cat(H).double().numpy(), torch.cat(A).double().numpy(), torch.cat(M).double().numpy()


def collect_states(n, seed, eps=0.25):
    """Teacher drives, with a random action 25% of the time so off-path states are covered too."""
    env = gym.make("LunarLander-v3")
    rng = np.random.default_rng(seed)
    out, o = [], env.reset(seed=seed)[0]
    while len(out) < n:
        q = quant(o)
        out.append(q)
        a = expert(q) if rng.random() > eps else int(rng.integers(4))
        o, _, term, trunc, _ = env.step(a)
        if term or trunc:
            o = env.reset(seed=int(rng.integers(1 << 30)))[0]
    return out


@torch.no_grad()
def control_states(model, tok, device, seeds, new_tokens=32):
    """Generate a continuation for each seed, then return h at every position, and the full logits."""
    hs, logits = [], []
    for s in seeds:
        ids, mask = tok.batch([s], device)
        seq = model.generate(input_ids=ids, attention_mask=mask, max_new_tokens=new_tokens, do_sample=False,
                             pad_token_id=tok.t.pad_token_id)
        out = model(input_ids=seq, output_hidden_states=True)
        hs.append(out.hidden_states[-1][0].float().cpu())
        logits.append(out.logits[0].float().cpu())
    return torch.cat(hs).double().numpy(), torch.cat(logits), [len(h) for h in hs]


def fit(Hg, Dg, Hc, lam, wc):
    """Weighted ridge with an unpenalised intercept: rows [Hg; Hc] -> targets [Dg; 0]."""
    X = np.vstack([Hg, Hc]) if Hc is not None else Hg
    Y = np.vstack([Dg, np.zeros((len(Hc), Dg.shape[1]))]) if Hc is not None else Dg
    w = np.concatenate([np.ones(len(Hg)), np.full(len(Hc), wc)]) if Hc is not None else np.ones(len(Hg))
    mu = (w[:, None] * X).sum(0) / w.sum()
    ybar = (w[:, None] * Y).sum(0) / w.sum()
    Xc = X - mu
    A = Xc.T @ (w[:, None] * Xc)
    A += lam * np.trace(A) / A.shape[0] * np.eye(A.shape[0])
    C = np.linalg.solve(A, Xc.T @ (w[:, None] * (Y - ybar)))
    e = ybar - mu @ C
    return C, e


def edit(model, ids, C, e):
    W = model.get_output_embeddings().weight
    new = torch.nn.Linear(W.shape[1], W.shape[0], bias=True, device=W.device, dtype=W.dtype)
    new.weight.data.copy_(W.data)
    new.bias.data.zero_()
    for k, t in enumerate(ids):
        new.weight.data[t] += torch.tensor(C[:, k], dtype=W.dtype, device=W.device)
        new.bias.data[t] += float(e[k])
    model.set_output_embeddings(new)
    model.config.tie_word_embeddings = False
    return model


@torch.no_grad()
def play(model, tok, device, ids, episodes, seed=1000, policy=None, visited=None):
    """All episodes run side by side, one batched forward pass per step. Returns per-episode scores.
    If `visited` is a list, every state the player reaches is appended to it (for DAgger)."""
    envs = [gym.make("LunarLander-v3") for _ in range(episodes)]
    obs = [env.reset(seed=seed + i)[0] for i, env in enumerate(envs)]
    score, done, steps = np.zeros(episodes), np.zeros(episodes, bool), np.zeros(episodes, int)
    off = total = 0
    while not done.all():
        live = np.flatnonzero(~done)
        qs = [quant(obs[i]) for i in live]
        if visited is not None:
            visited.extend(qs)
        if policy is None:
            lg = fwd(model, tok, [prompt(q) for q in qs], device).logits[:, -1]
            off += int((~torch.isin(lg.argmax(-1), torch.tensor(ids, device=lg.device))).sum())
            acts = lg[:, ids].argmax(-1).tolist()
        else:
            acts = [policy(q) for q in qs]
        total += len(live)
        for i, a in zip(live, acts):
            obs[i], r, term, trunc, _ = envs[i].step(a)
            score[i] += r
            steps[i] += 1
            done[i] = term or trunc
    return score, steps, off / max(total, 1)


def report(name, score, steps, off=None):
    tail = "" if off is None else f"  top token not an action {off:.0%}"
    print(f"[{name:13}] score mean {score.mean():7.1f}  solved (>=200) {int((score >= 200).sum())}/{len(score)}"
          f"  crashed (<0) {int((score < 0).sum())}  steps {int(steps.mean())}{tail}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--samples", type=int, default=10000)
    p.add_argument("--margin", type=float, default=4.0)
    p.add_argument("--lam", type=float, default=1e-3)
    p.add_argument("--control-weight", type=float, default=1.0)
    p.add_argument("--episodes", type=int, default=20, help="evaluation games (seeds 1000+)")
    p.add_argument("--rounds", type=int, default=8, help="DAgger rounds after the teacher-only fit")
    p.add_argument("--train-episodes", type=int, default=16, help="games the edited model flies per round")
    p.add_argument("--no-controls", dest="controls", action="store_false")
    p.add_argument("--save", help="write the first and final edits and the DAgger log to this .npz")
    args = p.parse_args()

    torch.manual_seed(0)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = HFTok(args.model)
    base = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32).to(device).eval()
    ids = [tok.encode(a)[-1] for a in ACTIONS]
    assert all(len(tok.encode(a)) == 1 for a in ACTIONS)
    print(f"device={device}  action tokens {dict(zip(ACTIONS, ids))}  prompt example {prompt([3, 28, -5, -12, 1, 0, 0, 0])!r}")
    t = time.time()

    report("teacher", *play(None, None, device, ids, args.episodes, policy=expert)[:2])
    report("before", *play(base, tok, device, ids, args.episodes))

    def targets(states):
        """h, action logits and the required change, for each state, from the unedited model."""
        y = np.array([expert(q) for q in states])
        H, A, M = logits_info(base, tok, [prompt(q) for q in states], device, ids)
        target = np.repeat((M - args.margin)[:, None], 4, 1)
        target[np.arange(len(y)), y] = M + args.margin
        return H, target - A, y, A, M

    states = collect_states(args.samples, seed=0)
    Hg, Dg, y, Ag, Mg = targets(states)
    print(f"teacher states: {len(states)}  action mix {np.bincount(y, minlength=4) / len(y)}")
    tr_seeds, va_seeds = SEEDS[:48], SEEDS[48:]
    Hc, _, _ = control_states(base, tok, device, tr_seeds)
    Hv, base_v, lens_v = control_states(base, tok, device, va_seeds)
    print(f"controls: {len(Hc)} positions from {len(tr_seeds)} seeds; held-out {len(Hv)} positions from {len(va_seeds)} seeds")
    Hc_ = Hc if args.controls else None

    # DAgger: the edited model flies, the teacher labels every state it reaches, refit on everything.
    # h does not depend on lm_head, so the unedited model gives the h of the edited one.
    log, edits = [], []
    for rnd in range(args.rounds + 1):
        C, e = fit(Hg, Dg, Hc_, args.lam, args.control_weight)
        edits.append((C, e))
        m = edit(copy.deepcopy(base), ids, C, e).to(device).eval()
        seen = []
        score, steps, off = play(m, tok, device, ids, args.train_episodes, seed=5000 + 100 * rnd, visited=seen)
        Hn, Dn, yn, An, _ = targets(seen)
        agree = np.mean((An + Hn @ C + e).argmax(1) == yn)
        report(f"round {rnd}", score, steps, off)
        print(f"{'':16}data {len(Hg)} states, on its own flight the edit agrees with the teacher {agree:.1%}")
        log.append({"round": rnd, "data": len(Hg), "agree": float(agree), "solved": int((score >= 200).sum()),
                    "games": len(score), "score": float(score.mean())})
        if rnd == args.rounds:
            break
        Hg, Dg = np.vstack([Hg, Hn]), np.vstack([Dg, Dn])

    final = play(m, tok, device, ids, args.episodes)
    report("final (eval)", *final)
    if args.save:
        np.savez(args.save, C0=edits[0][0], e0=edits[0][1], C=C, e=e, log=json.dumps(log),
                 eval=final[0], controls=args.controls, control_weight=args.control_weight)
        print("saved", args.save)
    with torch.no_grad():
        agree, kl, start = 0, 0.0, 0
        for seed, L in zip(va_seeds, lens_v):
            ids_b, mask = tok.batch([seed], device)
            seq = base.generate(input_ids=ids_b, attention_mask=mask, max_new_tokens=32, do_sample=False,
                                pad_token_id=tok.t.pad_token_id)
            lb = base_v[start:start + L].to(device)
            le = m(input_ids=seq).logits[0].float()
            agree += int((lb.argmax(-1) == le.argmax(-1)).sum())
            pb, pe = torch.log_softmax(lb, -1), torch.log_softmax(le, -1)
            kl += float((pb.exp() * (pb - pe)).sum(-1).sum())
            start += L
    n = sum(lens_v)
    print(f"held-out ordinary text: same top-1 token {agree / n:.1%}, mean KL {kl / n:.3f}")
    for q in ["The capital of Thailand is", "1 + 1 =", "There are 10"]:
        with torch.no_grad():
            a0 = tok.t.decode([int(fwd(base, tok, [q], device).logits[0, -1].argmax())])
            a1 = tok.t.decode([int(fwd(m, tok, [q], device).logits[0, -1].argmax())])
        print(f"      {q!r:30} base {a0!r:8} edited {a1!r}")
    print(f"done in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
