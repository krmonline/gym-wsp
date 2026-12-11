#!/usr/bin/env python3
"""LunarLander: grow a teacher with particle swarm optimization (PSO), from the game score alone.

Same policy as ga_teacher.py (MLP 8 -> 16 -> 4 on the LLM's rounded numbers), so the saved file works with
lunarlander_game.py --teacher. Each particle has a position (weights) and a velocity; every step it moves
toward its own best position and the swarm's best:

  v = w*v + c1*r1*(pbest - x) + c2*r2*(gbest - x);   x = x + v

The score is noisy (each step flies new games), so personal bests are re-scored on the same games as the
particles every step: a lucky old score cannot stay best forever.

  python pso_teacher.py --save pso_teacher.npz
"""
import argparse
import os
import time
from multiprocessing import Pool

import numpy as np

import lunarlander_wsp as ll
from ga_teacher import NP, scores


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--particles", type=int, default=64)
    p.add_argument("--episodes", type=int, default=16, help="games per particle per step")
    p.add_argument("--steps", type=int, default=300)
    p.add_argument("--w", type=float, default=0.72, help="inertia")
    p.add_argument("--c1", type=float, default=1.49, help="pull toward the particle's own best")
    p.add_argument("--c2", type=float, default=1.49, help="pull toward the swarm's best")
    p.add_argument("--vmax", type=float, default=0.5)
    p.add_argument("--eval-games", type=int, default=50)
    p.add_argument("--eval-seed", type=int, default=9000)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--save")
    args = p.parse_args()

    rng = np.random.default_rng(args.seed)
    n = args.particles
    x = rng.normal(size=(n, NP)) * 0.5
    v = rng.normal(size=(n, NP)) * 0.1
    pb, t0, best = x.copy(), time.time(), (-1e9, None)
    with Pool(os.cpu_count()) as pool:
        for s in range(args.steps):
            seeds = 100000 + s * args.episodes + np.arange(args.episodes)
            f = scores(pool, np.vstack([x, pb]), seeds).mean(1)
            fx, fp = f[:n], f[n:]
            better = fx > fp
            pb[better], fp[better] = x[better], fx[better]
            g = int(np.argmax(fp))
            r1, r2 = rng.random((n, NP)), rng.random((n, NP))
            v = np.clip(args.w * v + args.c1 * r1 * (pb - x) + args.c2 * r2 * (pb[g] - x), -args.vmax, args.vmax)
            x = x + v
            if s % 10 == 9 or s == args.steps - 1:
                top = np.argsort(-fp)[:4]
                val = scores(pool, pb[top], 7000 + np.arange(32))
                k = int(np.argmax(val.mean(1)))
                if val[k].mean() > best[0]:
                    best = (val[k].mean(), pb[top[k]].copy())
                print(f"step {s + 1:4}: swarm best {fp[g]:6.1f}  mean pbest {fp.mean():6.1f}"
                      f"  val {val[k].mean():6.1f} solved {(val[k] >= 200).sum():2}/32  ({time.time() - t0:.0f}s)", flush=True)
        w = best[1]
        test = scores(pool, [w], args.eval_seed + np.arange(args.eval_games))[0]
    print(f"[PSO teacher ] score mean {test.mean():7.1f}  solved (>=200) {(test >= 200).sum()}/{len(test)}  crashed {(test < 0).sum()}")
    print(f"total {time.time() - t0:.0f}s")
    if args.save:
        np.savez(args.save, w=w, hidden=16, scale=ll.SCALE, test=test)
        print("saved", args.save)


if __name__ == "__main__":
    main()
