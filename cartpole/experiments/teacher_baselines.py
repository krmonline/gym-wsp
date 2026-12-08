"""How good is the teacher? Compare K·q > 0 with simpler policies over 20 episodes (max 500 steps)."""
import common  # noqa: F401  (sets sys.path)
import gymnasium as gym
import numpy as np

import cartpole_wsp as c


def run(policy, n=20):
    env = gym.make("CartPole-v1")
    lens = []
    for e in range(n):
        o, k = env.reset(seed=1000 + e)[0], 0
        while k < 500:
            o, _, term, trunc, _ = env.step(policy(o))
            k += 1
            if term or trunc:
                break
        lens.append(k)
    return lens


rng = np.random.default_rng(0)
print("teacher (K·q>0):  ", run(lambda o: c.expert(c.quant(o))))
print("angle only (θ>0): ", run(lambda o: int(o[2] > 0)))
print("always right:     ", run(lambda o: 1))
print("random:           ", run(lambda o: int(rng.integers(2))))
