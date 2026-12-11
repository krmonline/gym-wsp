#!/usr/bin/env python3
"""Where is the ceiling? The same learner as the LLM edits, fed the game's numbers directly (no LLM).

Same recipe as lunarlander_game.py: random SiLU features + one ridge solve per round, DAgger with the
teacher, best round on validation games (7000+), test on fresh games (9000+). Only the input differs:

  q        the 8 rounded numbers the LLM sees in its prompt (x20, integers)
  q+prev   the same, plus the previous step's 8 numbers (direction of change)
  float    the exact numbers (no rounding)
  float+prev

If these land about as often as the teacher (43/50 on seeds 9000+) while the LLM edits stay near 37,
the bottleneck is how the LLM reads the numbers. If they also stop near 37, it is the learner.

  python raw_baseline.py
  python raw_baseline.py --neurons 1024
"""
import argparse

import gymnasium as gym
import numpy as np

import lunarlander_wsp as ll


def silu(z):
    return z / (1 + np.exp(-z))


class Raw:
    def __init__(self, kind, K, rng):
        self.kind, self.K, self.rng = kind, K, rng

    def inp(self, o, prev):
        x = np.array(ll.quant(o), float) if self.kind.startswith("q") else np.asarray(o, float) * ll.SCALE
        if self.kind.endswith("prev"):
            p = np.array(ll.quant(prev), float) if self.kind.startswith("q") else np.asarray(prev, float) * ll.SCALE
            x = np.concatenate([x, x - p])
        return x

    def setup(self, Xin):
        self.mu, self.sd = Xin.mean(0), Xin.std(0) + 1e-6
        d = Xin.shape[1]
        self.R = self.rng.normal(size=(d, self.K)) / np.sqrt(d)
        self.b = self.rng.normal(size=self.K)

    def feats(self, Xin):
        Z = (Xin - self.mu) / self.sd
        return np.hstack([Z, silu(Z @ self.R + self.b), np.ones((len(Z), 1))])

    def fit(self, Xin, y, lam):
        F = self.feats(Xin)
        T = -np.ones((len(y), 4))
        T[np.arange(len(y)), y] = 1
        A = F.T @ F
        self.Wt = np.linalg.solve(A + lam * np.trace(A) / len(A) * np.eye(len(A)), F.T @ T)

    def act(self, Xin):
        return (self.feats(Xin) @ self.Wt).argmax(1)


def play(pol, seeds, record=None):
    envs = [gym.make("LunarLander-v3") for _ in seeds]
    obs = [e.reset(seed=s)[0] for e, s in zip(envs, seeds)]
    prev = [o.copy() for o in obs]
    R, done = np.zeros(len(seeds)), np.zeros(len(seeds), bool)
    while not done.all():
        live = np.flatnonzero(~done)
        Xin = np.array([pol.inp(obs[i], prev[i]) for i in live])
        acts = pol.act(Xin)
        for i, x, a in zip(live, Xin, acts):
            if record is not None:
                record.append((x, ll.expert(ll.quant(obs[i]))))
            prev[i] = obs[i]
            obs[i], r, term, trunc, _ = envs[i].step(int(a))
            R[i] += r
            done[i] = term or trunc
    return R


def teacher_states(pol, n, seed, eps=0.25):
    env, rng = gym.make("LunarLander-v3"), np.random.default_rng(seed)
    o = env.reset(seed=seed)[0]
    prev, out = o.copy(), []
    while len(out) < n:
        q = ll.quant(o)
        out.append((pol.inp(o, prev), ll.expert(q)))
        a = ll.expert(q) if rng.random() > eps else int(rng.integers(4))
        prev = o
        o, _, term, trunc, _ = env.step(a)
        if term or trunc:
            o = env.reset(seed=int(rng.integers(1 << 30)))[0]
            prev = o.copy()
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kinds", default="q,q+prev,float,float+prev")
    p.add_argument("--neurons", type=int, default=256)
    p.add_argument("--rounds", type=int, default=12)
    p.add_argument("--train-games", type=int, default=32)
    p.add_argument("--lam", type=float, default=1e-3)
    p.add_argument("--seed", type=int, default=1)
    args = p.parse_args()

    for kind in args.kinds.split(","):
        pol = Raw(kind, args.neurons, np.random.default_rng(args.seed))
        data = teacher_states(pol, 10000, seed=0)
        pol.setup(np.array([d[0] for d in data]))
        best = (-1e9, None, -1)
        for rnd in range(args.rounds + 1):
            pol.fit(np.array([d[0] for d in data]), np.array([d[1] for d in data]), args.lam)
            seen = []
            play(pol, list(range(5000 + 100 * rnd, 5000 + 100 * rnd + args.train_games)), seen)
            v = play(pol, list(range(7000, 7050)))
            if v.mean() > best[0]:
                best = (v.mean(), pol.Wt.copy(), rnd)
            data += seen
        pol.Wt = best[1]
        test = play(pol, list(range(9000, 9050)))
        print(f"[{kind:11}] K={args.neurons} best round {best[2]:2}: test seeds 9000+ solved {(test >= 200).sum()}/50"
              f" mean {test.mean():6.1f}  (val mean {best[0]:.1f}, data {len(data)})", flush=True)


if __name__ == "__main__":
    main()
