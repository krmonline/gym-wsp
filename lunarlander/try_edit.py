#!/usr/bin/env python3
"""Try saved edits yourself: watch the model land, score it on any seeds, or check ordinary text.

Edits are applied in the order given (a two-layer edit = the lower one first, then the one on top).

  python try_edit.py game_L20_K256.npz game_L20_L30.npz --watch            # watch 3 games in a window
  python try_edit.py game_L20_K256.npz game_L20_L30.npz --games 100 --seed 9000
  python try_edit.py game_L30_K256.npz --games 50                          # one layer
  python try_edit.py --games 50                                            # original model, no edit
  python try_edit.py --teacher --games 50                                  # the teacher (heuristic)
  python try_edit.py game_L20_K256.npz game_L20_L30.npz --text "The capital of France is"

Every stage is printed with the time since start. If it hangs, add --debug: every 20 s with no
progress it prints where the program is (a Python traceback), without stopping it.
"""
import faulthandler
import sys
import time

T0 = time.time()


def stage(msg):
    print(f"[{time.time() - T0:6.1f}s] {msg}", flush=True)


if "--debug" in sys.argv:
    faulthandler.dump_traceback_later(20, repeat=True)
stage(f"python {sys.executable}")
stage("import numpy, torch ...")
import argparse  # noqa: E402

import numpy as np  # noqa: E402,F401
import torch  # noqa: E402

stage(f"torch {torch.__version__}, MPS available: {torch.backends.mps.is_available()}")
stage("import gymnasium ...")
import gymnasium as gym  # noqa: E402

stage("import transformers ...")
from transformers import AutoModelForCausalLM  # noqa: E402

stage("import lunarlander code ...")
import lunarlander_game as lgm  # noqa: E402
import lunarlander_wsp as ll  # noqa: E402

NAMES = ["nothing", "left engine", "main engine", "right engine"]


def watch(model, tok, device, ids, games, seed, teacher, verbose):
    for i in range(games):
        stage(f"game {i + 1}/{games}: opening the window (pygame) ...")
        env = gym.make("LunarLander-v3", render_mode="human")
        obs, _ = env.reset(seed=seed + i)
        stage("window open, playing (look for a pygame window; it may be behind the terminal)")
        total, step, done = 0.0, 0, False
        while not done:
            q = ll.quant(obs)
            if teacher:
                a = ll.expert(q)
            else:
                with torch.no_grad():
                    lg = ll.fwd(model, tok, [ll.prompt(q)], device).logits[0, -1]
                a = int(lg[ids].argmax())
            if verbose and step % 25 == 0:
                stage(f"step {step:3}  prompt {ll.prompt(q)!r:34} -> {a} ({NAMES[a]}), teacher says {ll.expert(q)}")
            obs, r, term, trunc, _ = env.step(a)
            total, step, done = total + r, step + 1, term or trunc
        env.close()
        print(f"game seed {seed + i}: score {total:6.1f} in {step} steps -> {'LANDED' if total >= 200 else 'not solved'}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("edits", nargs="*", help=".npz files from lunarlander_game.py --save, in order")
    p.add_argument("--model", default="HuggingFaceTB/SmolLM2-135M-Instruct")
    p.add_argument("--games", type=int, default=3)
    p.add_argument("--seed", type=int, default=9000, help="first game seed (training used 5000+, 7000+; tests 2000+)")
    p.add_argument("--watch", action="store_true", help="open a window and play the games one by one")
    p.add_argument("--verbose", action="store_true", help="with --watch: print the prompt and action every 25 steps")
    p.add_argument("--teacher", action="store_true", help="play the teacher instead of the model")
    p.add_argument("--fmt", help="prompt format (prompt_formats.py); default: the one saved in the last edit, else plain")
    p.add_argument("--debug", action="store_true", help="print a traceback every 20 s without progress")
    p.add_argument("--text", help="compare the original and the edited model on this prompt")
    args = p.parse_args()

    import os
    from prompt_formats import FORMATS
    fmt = args.fmt or next((str(np.load(e)["fmt"]) for e in reversed(args.edits) if "fmt" in np.load(e).files), "plain")
    ll.prompt = FORMATS[fmt]
    stage(f"prompt format: {fmt}  e.g. {ll.prompt([3, 15, 1, -13, 5, 1, 0, 0])!r}")
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    stage(f"device {device}; HF_HUB_OFFLINE={os.environ.get('HF_HUB_OFFLINE', 'not set (will contact huggingface.co)')}")
    stage("loading tokenizer ...")
    tok = ll.HFTok(args.model)
    stage("loading model ...")
    model = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32)
    stage(f"moving model to {device} ...")
    model = model.to(device).eval()
    ids = [tok.encode(a)[-1] for a in ll.ACTIONS]
    for path in args.edits:
        stage(f"applying {path} ...")
        model, layer = lgm.apply_edit(model, path)
        stage(f"applied {path} (layer {layer})")
    model.eval()
    stage("test forward pass ...")
    with torch.no_grad():
        ll.fwd(model, tok, [ll.prompt(ll.quant(np.zeros(8)))], device)
    stage("model ready")
    name = "teacher" if args.teacher else ("edited" if args.edits else "original")

    if args.text:
        orig = AutoModelForCausalLM.from_pretrained(args.model, dtype=torch.float32).to(device).eval()
        for label, m in [("original", orig), ("edited", model)]:
            i_, m_ = tok.batch([args.text], device)
            out = m.generate(input_ids=i_, attention_mask=m_, max_new_tokens=40, do_sample=False,
                             pad_token_id=tok.t.pad_token_id)
            print(f"--- {label}:\n{tok.t.decode(out[0][i_.shape[1]:], skip_special_tokens=True)}")
        return

    if args.watch:
        if args.debug:
            faulthandler.cancel_dump_traceback_later()  # the game loop itself is slow-ish; keep output readable
        watch(model, tok, device, ids, args.games, args.seed, args.teacher, args.verbose)
        return

    stage(f"playing {args.games} games (batched, no window) ...")
    with torch.no_grad():
        res = ll.play(model, tok, device, ids, args.games, seed=args.seed,
                      policy=ll.expert if args.teacher else None)
    ll.report(name, *res)
    print("scores:", " ".join(f"{s:.0f}" for s in res[0]))


if __name__ == "__main__":
    main()
