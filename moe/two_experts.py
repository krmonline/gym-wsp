#!/usr/bin/env python3
"""Two experts in one model: LunarLander and CartPole, each behind its own tag router. No training.

Prompts declare the game with a fixed tag (router_probe.py --tag showed it separates cleanly):
  "[lunar] x=3 y=28 vx=-5 vy=-12 angle=1 spin=0 left=0 right=0:"     -> token 0/1/2/3
  "[cartpole] pos=1 vel=-2 angle=3 spin=4:"                         -> token 0/1

Each expert = gated neurons appended to layer 30's MLP (as lunarlander_gate.py), one per action:
    neuron = SiLU(g_game . x) * (u . x)
  g_game: ridge router, own game -> +1, the other game and ordinary text -> -1, median own game = 16 (--level).
  u: ridge readout, refit by DAgger on the states the edited model visits.
Both experts sit in the same MLP. Layer 30 is the last layer, so neither changes the other's input x;
they can only interfere through a gate that leaks (SiLU of a negative score is small but not 0).

Measured: each game alone vs both installed, ordinary text (base vs both), cross-talk, untagged prompts.
  python moe/two_experts.py --save moe/two_experts.npz
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "lunarlander"), os.path.join(HERE, "..", "cartpole"), HERE]

import gymnasium as gym  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from transformers import AutoModelForCausalLM  # noqa: E402

import cartpole_wsp as cp  # noqa: E402
import lunarlander_gate as lg  # noqa: E402
import lunarlander_wsp as ll  # noqa: E402
import router_probe as rp  # noqa: E402
from lunarlander_game import append_neurons  # noqa: E402

L = 29  # layer 30, 0-based
NAMES = rp.NAMES


def prompt(game, q, tag=True):
    names = NAMES["lunar" if game == "lunar" else "cartpole"]
    vals = " ".join(f"{k}={v}" for k, v in zip(names, q)) + ":"
    return f"[{game}] {vals}" if tag else vals


GAMES = {
    "lunar": dict(env="LunarLander-v3", quant=ll.quant, expert=ll.expert, collect=ll.collect_states,
                  actions=["0", "1", "2", "3"], max_steps=1000),
    "cartpole": dict(env="CartPole-v1", quant=cp.quant, expert=cp.expert, collect=cp.collect_states,
                     actions=["0", "1"], max_steps=500),
}


@torch.no_grad()
def play(model, tok, device, game, episodes, seed, visited=None, tag=True):
    G = GAMES[game]
    ids = G["ids"]
    envs = [gym.make(G["env"]) for _ in range(episodes)]
    obs = [e.reset(seed=seed + i)[0] for i, e in enumerate(envs)]
    score, done, steps = np.zeros(episodes), np.zeros(episodes, bool), np.zeros(episodes, int)
    off = total = 0
    while not done.all():
        live = np.flatnonzero(~done)
        qs = [G["quant"](obs[i]) for i in live]
        if visited is not None:
            visited.extend(qs)
        lgt = ll.fwd(model, tok, [prompt(game, q, tag) for q in qs], device).logits[:, -1]
        off += int((~torch.isin(lgt.argmax(-1), torch.tensor(ids, device=lgt.device))).sum())
        acts = lgt[:, ids].argmax(-1).tolist()
        total += len(live)
        for i, a in zip(live, acts):
            obs[i], r, term, trunc, _ = envs[i].step(a)
            score[i] += r
            steps[i] += 1
            done[i] = term or trunc or steps[i] >= G["max_steps"]
    return score, steps, off / max(total, 1)


def report(name, game, res):
    score, steps, off = res
    if game == "lunar":
        tail = f"landed (>=200) {int((score >= 200).sum())}/{len(score)}"
    else:
        tail = f"full 500 steps {int((steps >= 500).sum())}/{len(score)}"
    print(f"  [{name:22}] {game:8} mean {score.mean():7.1f}  {tail}  top token not an action {off:.0%}")
    return {"mean": float(score.mean()), "n": len(score), "good": int(((score >= 200) if game == "lunar" else (steps >= 500)).sum())}


def info(model, probe, tok, device, ids, texts):
    return lg.info(model, probe, tok, device, ids, texts)


def write_dirs(model, ids):
    return lg.write_directions(model, ids)


def build(base, parts):
    """parts: list of dicts with gate rows gr, up rows ur, down columns dc. All appended to layer 30's MLP of a copy."""
    import copy
    m = copy.deepcopy(base)
    gr = np.vstack([q["gr"] for q in parts])
    ur = np.vstack([q["ur"] for q in parts])
    dc = np.hstack([q["dc"] for q in parts])
    append_neurons(m, L, gr, ur, dc)
    m.config.intermediate_size = m.model.layers[L].mlp.gate_proj.out_features
    return m.eval()


@torch.no_grad()
def text_check(base, m, tok, device, seeds):
    agree, kl, n = 0, 0.0, 0
    for s in seeds:
        i_, mk = tok.batch([s], device)
        seq = base.generate(input_ids=i_, attention_mask=mk, max_new_tokens=32, do_sample=False,
                            pad_token_id=tok.t.pad_token_id)
        lb, le = base(input_ids=seq).logits[0].float(), m(input_ids=seq).logits[0].float()
        agree += int((lb.argmax(-1) == le.argmax(-1)).sum())
        pb, pe = torch.log_softmax(lb, -1), torch.log_softmax(le, -1)
        kl += float((pb.exp() * (pb - pe)).sum())
        n += len(lb)
    return agree / n, kl / n


@torch.no_grad()
def last_token_check(base, m, tok, device, texts, bs=64):
    """Same top-1 next token at the end of each text (the model-written texts, unseen by the routers)."""
    same = 0
    for i in range(0, len(texts), bs):
        a = ll.fwd(base, tok, texts[i:i + bs], device).logits[:, -1].argmax(-1)
        b = ll.fwd(m, tok, texts[i:i + bs], device).logits[:, -1].argmax(-1)
        same += int((a == b).sum())
    return same / len(texts)


def bias_direction(X):
    """c with c.x ~ 1 for every prompt (game or text): the MLP has no bias, this stands in for one."""
    A = X.T @ X
    return np.linalg.solve(A + 1e-3 * np.trace(A) / A.shape[0] * np.eye(A.shape[0]), X.sum(0))


def random_rows(X, g, c, K, beta, level, seed, pcs=16):
    """K random SiLU neurons whose gate is r.(x-mu)/sd + b + beta*(g.x - level): normal on game prompts,
    pushed far below 0 on text (g.x << 0 there). Constants are written along c. The up factor is c.x ~ 1.
    r lies in the top `pcs` principal directions of the game's x: fully random r swing up to ~170 sd on text
    (text sits far from the game data), too far for the push to hold them shut; 16 PCs swing at most ~45."""
    rng = np.random.default_rng(seed)
    mu = X.mean(0)
    Vt = np.linalg.svd(X - mu, full_matrices=False)[2]
    Rr = Vt[:pcs].T @ rng.normal(size=(pcs, K))
    sd = ((X - mu) @ Rr).std(0) + 1e-9
    b = rng.normal(size=K)
    const = b - (mu @ Rr) / sd - beta * level
    return (Rr / sd).T + beta * g[None, :] + const[:, None] * c[None, :], np.tile(c, (K, 1))


def acts(X, part):
    return lg.silu(X @ part["gr"].T) * (X @ part["ur"].T)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--samples", type=int, default=6000, help="teacher states per game")
    p.add_argument("--margin", type=float, default=4.0)
    p.add_argument("--lam", type=float, default=1e-3)
    p.add_argument("--rounds", type=int, default=10)
    p.add_argument("--train-games", type=int, default=16)
    p.add_argument("--eval-games", type=int, default=50)
    p.add_argument("--eval-seed", type=int, default=2000)
    p.add_argument("--gen", type=int, default=8000)
    p.add_argument("--kv", type=int, default=2000)
    p.add_argument("--level", type=float, default=16.0,
                   help="median gate score on own game. 8 leaks: SiLU(-1.3) = -0.28 changed 0.6%% of texts; 16 changes none")
    p.add_argument("--neurons", type=int, default=0, help="random SiLU neurons for the lunar expert (game-only recipe)")
    p.add_argument("--beta", type=float, default=2.0, help="how hard the gate pushes the random neurons off outside the game")
    p.add_argument("--pcs", type=int, default=16, help="random neurons read only the top game principal directions")
    p.add_argument("--teacher", help="ga_teacher.py --save file: teach lunar with it instead of gymnasium's heuristic")
    p.add_argument("--save")
    args = p.parse_args()

    torch.manual_seed(0)
    t0 = time.time()
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    tok = ll.HFTok(args.model)
    base = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32).to(device).eval()
    probe = lg.Probe(base)
    if args.teacher:
        from ga_teacher import Teacher
        ll.expert = GAMES["lunar"]["expert"] = Teacher(args.teacher)
    for g, G in GAMES.items():
        G["ids"] = [tok.encode(a)[-1] for a in G["actions"]]
        G["D"] = write_dirs(base, G["ids"])

    # ---- data: teacher states per game, ordinary text split in halves
    data = {}
    for g, G in GAMES.items():
        S = G["collect"](args.samples, seed=0)
        y = np.array([G["expert"](q) for q in S])
        data[g] = [*info(base, probe, tok, device, G["ids"], [prompt(g, q) for q in S]), y]
    text = ll.SEEDS + rp.TEXT_EXTRA + rp.kv_texts(args.kv, seed=2) + rp.gen_texts(base, tok, device, args.gen, seed=3)
    perm = np.random.default_rng(0).permutation(len(text))
    tr, te = [text[i] for i in perm[::2]], [text[i] for i in perm[1::2]]
    Xt = rp.xs(base, probe_hooks(probe), tok, device, tr)
    Xte = rp.xs(base, probe_hooks(probe), tok, device, te)
    Xtricky = rp.xs(base, probe_hooks(probe), tok, device, rp.TRICKY)

    # ---- routers
    gates = {}
    for g in GAMES:
        other = [o for o in GAMES if o != g][0]
        w = rp.fit(data[g][0], np.vstack([data[other][0], Xt]))
        gates[g] = w * args.level / np.median(data[g][0] @ w)
    print("routers (score g.x at layer 30; SiLU opens above ~2):")
    for g in GAMES:
        other = [o for o in GAMES if o != g][0]
        s = lambda X: X @ gates[g]  # noqa: E731
        print(f"  {g:8}: own min {s(data[g][0]).min():6.2f}  | {other} max {s(data[other][0]).max():6.2f}"
              f"  | unseen text max {s(Xte).max():6.2f} (open {np.mean(s(Xte) > 2):.2%})  | tricky max {s(Xtricky).max():6.2f}")

    # ---- each expert: ridge readout + DAgger, on the base model's x (layer 30 is last: experts don't move x)
    def needed(A, M, y, k):
        T = np.repeat((M - args.margin)[:, None], k, 1)
        T[np.arange(len(y)), y] = M + args.margin
        return T - A

    c = bias_direction(np.vstack([data[g][0] for g in GAMES] + [Xt]))
    print(f"bias direction c.x: game {np.mean(data['lunar'][0] @ c):.3f}±{np.std(data['lunar'][0] @ c):.3f}"
          f" | unseen text {np.mean(Xte @ c):.3f}±{np.std(Xte @ c):.3f} (min {np.min(Xte @ c):.2f})")

    parts, logs = {}, {}
    for g, G in GAMES.items():
        X, R, A, M, y = data[g]
        k = len(G["ids"])
        K = args.neurons if g == "lunar" else 0
        print(f"\nexpert {g}: {k} gated linear neurons + {K} random SiLU neurons, DAgger")
        lin = {"gr": np.tile(gates[g], (k, 1))}
        rnd_part = None
        if K:
            GR, UR = random_rows(X, gates[g], c, K, args.beta, args.level, seed=1, pcs=args.pcs)
            rnd_part = {"gr": GR, "ur": UR}
            on = acts(Xte, rnd_part)
            print(f"  random neurons on unseen text: gate max {np.max(Xte @ GR.T):.2f}, |activation| max {np.abs(on).max():.4f}"
                  f" | on game: gate std {np.std(X @ GR.T):.2f}, open (>0) {np.mean(X @ GR.T > 0):.0%}")
        Dn = needed(A, M, y, k)
        best, logs[g] = None, []

        def feats(X):
            F = lg.silu(X @ gates[g])[:, None] * X
            return np.hstack([F, acts(X, rnd_part)]) if K else F

        def make(Wt):
            U, V = Wt[:X.shape[1]], Wt[X.shape[1]:]
            q = dict(lin, ur=U.T, dc=G["D"], Lm=np.eye(k))
            if K:
                q = {"gr": np.vstack([q["gr"], rnd_part["gr"]]), "ur": np.vstack([q["ur"], rnd_part["ur"]]),
                     "dc": np.hstack([G["D"], G["D"] @ V.T]), "Lm": np.vstack([np.eye(k), V])}
            return q

        for rnd in range(args.rounds + 1):
            F = feats(X)
            AA = F.T @ F
            Wt = np.linalg.solve(AA + args.lam * np.trace(AA) / AA.shape[0] * np.eye(AA.shape[0]), F.T @ (Dn * lg.rms(R)[:, None]))
            part = make(Wt)
            m = build(base, [part])
            seen = []
            res = play(m, tok, device, g, args.train_games, seed=5000 + 100 * rnd, visited=seen)
            r = report(f"round {rnd}", g, res)
            logs[g].append({"round": rnd, **r})
            if best is None or r["mean"] >= best[0]:
                best = (r["mean"], part)
            del m
            if rnd == args.rounds:
                break
            yn = np.array([G["expert"](q) for q in seen])
            Xn, Rn, An, Mn = info(base, probe, tok, device, G["ids"], [prompt(g, q) for q in seen])
            X, R, Dn = np.vstack([X, Xn]), np.vstack([R, Rn]), np.vstack([Dn, needed(An, Mn, yn, k)])
        parts[g] = best[1]

    # ---- evaluation: alone vs together
    print(f"\neval: {args.eval_games} fresh games per game, seeds {args.eval_seed}+")
    out = {}
    both = build(base, [parts["lunar"], parts["cartpole"]])
    for g in GAMES:
        alone = build(base, [parts[g]])
        out[g, "alone"] = report(f"{g} expert only", g, play(alone, tok, device, g, args.eval_games, args.eval_seed))
        del alone
        out[g, "both"] = report("both experts", g, play(both, tok, device, g, args.eval_games, args.eval_seed))
        out[g, "untagged"] = report("both, prompt w/o tag", g, play(both, tok, device, g, min(10, args.eval_games), args.eval_seed, tag=False))
        out[g, "base"] = report("base model", g, play(base, tok, device, g, min(10, args.eval_games), args.eval_seed))

    # cross-talk: how much does the OTHER expert move this game's action logits?
    print("\ncross-talk (other expert's neurons on this game's prompts):")
    for g in GAMES:
        other = [o for o in GAMES if o != g][0]
        X, R = data[g][0], data[g][1]
        delta = acts(X, parts[other]) @ parts[other]["Lm"] / lg.rms(R)[:, None]
        print(f"  on {g:8} prompts: {other} gate max {np.max(X @ gates[other]):6.2f}, its logit push |max| {np.abs(delta).max():.4f}")

    # ordinary text
    a, kl = text_check(base, both, tok, device, ll.SEEDS[48:])
    lt = last_token_check(base, both, tok, device, te)
    lt_tricky = last_token_check(base, both, tok, device, rp.TRICKY)
    print(f"\nordinary text, both experts installed: held-out continuations same top-1 {a:.1%} (KL {kl:.4f}) |"
          f" {len(te)} unseen texts, last token same {lt:.2%} | tricky same {lt_tricky:.0%}")
    for q in ["The capital of Thailand is", "1 + 1 =", "x=3 y=28 z=5:", "[chess] e4 e5:"]:
        with torch.no_grad():
            a0 = tok.t.decode([int(ll.fwd(base, tok, [q], device).logits[0, -1].argmax())])
            a1 = tok.t.decode([int(ll.fwd(both, tok, [q], device).logits[0, -1].argmax())])
        print(f"      {q!r:30} base {a0!r:8} both {a1!r}")

    if args.save:
        np.savez(args.save, **{f"{g}_{k}": v for g in parts for k, v in parts[g].items()}, c=c,
                 log=json.dumps({"dagger": logs, "eval": {f"{g}/{k}": v for (g, k), v in out.items()},
                                 "text_same": a, "text_kl": kl, "last_token_same": lt}))
        print("saved", args.save)
    print(f"done in {time.time() - t0:.0f}s")


class probe_hooks:  # adapter: router_probe.xs reads hooks.x
    def __init__(self, probe):
        self.p = probe

    @property
    def x(self):
        return self.p.x


if __name__ == "__main__":
    main()
