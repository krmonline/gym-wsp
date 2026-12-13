#!/usr/bin/env python3
"""See it for yourself: SmolLM2-135M with two experts written into layer 30, in a local web page.

Loads the original model from Hugging Face, appends the saved neurons (moe/combo_pcs16_b2.npz, 3.6 MB,
no training at run time) and opens http://127.0.0.1:7860 with three tabs:

  Play   watch the model play LunarLander or CartPole, live, with both gates on screen;
         take the tag away or remove an expert and see what happens
  Text   type anything: the original and the edited model side by side, and every gate's value
  Proof  what was added, and a check that every original weight is unchanged

  pip install torch transformers "gymnasium[box2d]" gradio
  python moe/demo.py                     # add --cpu to skip the Apple GPU, --port to change the port
"""
import argparse
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in ("NO_PROXY", "no_proxy"):                     # never send requests for this page through a proxy
    os.environ[_k] = ",".join(x for x in [os.environ.get(_k, ""), "127.0.0.1", "localhost"] if x)
sys.path.insert(0, HERE)

import gradio as gr  # noqa: E402
from gradio import networking  # noqa: E402

# Before opening, Gradio checks its own page once with a 3 s timeout and gives up on the first timeout.
# The very first request to the page can take longer, so the check fails although the server works. Ask again.
_url_ok = networking.url_ok
networking.url_ok = lambda url: any(_url_ok(url) for _ in range(10))
import gymnasium as gym  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from transformers import AutoModelForCausalLM  # noqa: E402

import two_experts as te  # noqa: E402  (also puts lunarlander/ and cartpole/ on the path)
import lunarlander_wsp as ll  # noqa: E402

NAME = "HuggingFaceTB/SmolLM2-135M-Instruct"
LAYER = te.L                     # 0-based index of layer 30
LABEL = {"lunar": "LunarLander", "cartpole": "CartPole"}


class App:
    def __init__(self, edit, device):
        self.device = device
        self.tok = ll.HFTok(NAME)
        self.base = AutoModelForCausalLM.from_pretrained(NAME, dtype=torch.float32).to(device).eval()
        E = np.load(edit)
        self.parts = {g: {k: E[f"{g}_{k}"] for k in ("gr", "ur", "dc", "Lm")} for g in LABEL}
        self.gate = {g: self.parts[g]["gr"][0] for g in LABEL}     # first gate row = the game's router g
        for g, G in te.GAMES.items():
            G["ids"] = [self.tok.encode(a)[-1] for a in G["actions"]]
        self.models, self.x = {}, None
        self._hook(self.base)

    def _hook(self, m):
        m.model.layers[LAYER].mlp.register_forward_hook(lambda mod, i, o: setattr(self, "x", i[0].detach()))

    def model(self, experts):
        key = tuple(sorted(experts))
        if not key:
            return self.base
        if key not in self.models:
            m = te.build(self.base, [self.parts[g] for g in key])     # deep copy of the original + appended neurons
            self._hook(m)
            self.models[key] = m
        return self.models[key]

    def gates(self):
        x = self.x[0, -1].float().cpu().numpy().astype(np.float64)
        return {g: float(x @ self.gate[g]) for g in LABEL}

    @torch.no_grad()
    def logits(self, m, text):
        return ll.fwd(m, self.tok, [text], self.device).logits[0, -1].float()


def gate_md(gv):
    rows = []
    for g, v in gv.items():
        state = "🟢 **open**" if v > 12 else ("🟡 half open: the expert pushes at partial strength" if v > 2 else "⚪ shut")
        rows.append(f"| gate `{g}` | {v:+.1f} | {state} |")
    return "| | g·x | |\n|---|---|---|\n" + "\n".join(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--edit", default=os.path.join(HERE, "combo_pcs16_b2.npz"))
    p.add_argument("--cpu", action="store_true")
    p.add_argument("--port", type=int, default=7860)
    p.add_argument("--share", action="store_true", help="also make a temporary public gradio.live link (anyone with it can use the app)")
    args = p.parse_args()
    device = "cpu" if args.cpu or not torch.backends.mps.is_available() else "mps"
    print(f"loading {NAME} on {device} ...")
    app = App(args.edit, device)

    def play(game, use_tag, experts, seed):
        m = app.model(experts)
        G = te.GAMES[game]
        env = gym.make(G["env"], render_mode="rgb_array")
        obs = env.reset(seed=int(seed))[0]
        score, step, off = 0.0, 0, 0
        while True:
            q = G["quant"](obs)
            text = te.prompt(game, q, use_tag)
            lg = app.logits(m, text)
            gv = app.gates()
            ids = G["ids"]
            a = int(lg[ids].argmax())
            off += int(int(lg.argmax()) not in ids)
            obs, r, term, trunc, _ = env.step(a)
            score += r
            step += 1
            done = term or trunc or step >= G["max_steps"]
            if step % 2 == 0 or done:
                if game == "lunar":
                    verdict = ("✅ landed" if score >= 200 else "❌ crashed / failed") if done else "flying…"
                    head = f"**step {step}** · score **{score:.0f}** · {verdict} (≥ 200 = landed)"
                else:
                    verdict = ("✅ balanced all 500 steps" if step >= 500 else "❌ the pole fell") if done else "balancing…"
                    head = f"**step {step}** / 500 · {verdict}"
                info = (f"{head}\n\nprompt the model sees: `{text}`\n\nmodel pressed **{G['actions'][a]}**"
                        f" · top token was not an action on {off / step:.0%} of steps (the best action token is used)\n\n"
                        + gate_md(gv))
                yield env.render(), info
            if done:
                break

    def compare(text, experts):
        if not text.strip():
            return "Type something."
        m = app.model(experts)
        out = []
        for name, mod in (("original", app.base), ("edited", m)):
            lg = app.logits(mod, text)
            if name == "edited":
                gv = app.gates()
            pr = torch.softmax(lg, -1)
            top = torch.topk(pr, 5)
            tops = ", ".join(f"`{app.tok.t.decode([int(i)])!r}` {float(v):.0%}" for v, i in zip(top.values, top.indices))
            ids, mask = app.tok.batch([text], app.device)
            with torch.no_grad():
                seq = mod.generate(input_ids=ids, attention_mask=mask, max_new_tokens=24, do_sample=False,
                                   pad_token_id=app.tok.t.pad_token_id)
            cont = app.tok.t.decode(seq[0, ids.shape[1]:], skip_special_tokens=True)
            out.append(f"**{name} model**  \nnext token: {tops}  \ncontinues: {cont!r}")
        same = "✅ same next token" if out[0].split("next token: ")[1].split(",")[0] == out[1].split("next token: ")[1].split(",")[0] else "⚠️ different next token"
        return "\n\n".join(out) + f"\n\n{same}\n\n" + gate_md(gv) + "\n\nA gate opens above about +2. Try `[lunar] x=0 y=28 vx=0 vy=-5 angle=0 spin=0 left=0 right=0:`"

    def proof(experts):
        m = app.model(experts or list(LABEL))
        nb = app.base.model.layers[LAYER].mlp.gate_proj.out_features
        nm = m.model.layers[LAYER].mlp.gate_proj.out_features
        same, total = 0, 0
        pb = dict(app.base.named_parameters())
        for k, v in m.named_parameters():
            w = pb[k]
            if v.shape != w.shape:                                    # the widened MLP of layer 30: compare the original part
                v = v[:w.shape[0]] if v.shape[0] != w.shape[0] else v[:, :w.shape[1]]
            total += 1
            same += int(torch.equal(v, w))
        added = sum(app.parts[g]["gr"].shape[0] for g in (experts or LABEL))
        lines = [f"**Layer 30 MLP:** {nb:,} → {nm:,} neurons (+{added}: "
                 + ", ".join(f"{LABEL[g]} {app.parts[g]['gr'].shape[0]}" for g in (experts or LABEL)) + ")",
                 f"**Original weights unchanged:** {same} / {total} weight matrices are bit-for-bit identical"
                 + (" ✅" if same == total else " ❌"),
                 f"**Added numbers:** {sum(3 * 576 * app.parts[g]['gr'].shape[0] for g in (experts or LABEL)):,}"
                 f" (gate, up and down rows of 576 each) on top of {sum(p.numel() for p in app.base.parameters()):,}",
                 "Every other layer, the embeddings and lm_head are the original SmolLM2-135M-Instruct.",
                 "The new neurons were written in closed form (ridge regression + DAgger), not trained by gradient descent."]
        return "\n\n".join(lines)

    with gr.Blocks(title="gym-wsp · two experts in one model") as ui:
        gr.Markdown("# Two games in one 135M LLM\nSmolLM2-135M-Instruct + neurons written into layer 30. "
                    "Each game's neurons sit behind a gate that opens only on its tag (`[lunar]`, `[cartpole]`).")
        experts = gr.CheckboxGroup(list(LABEL), value=list(LABEL), label="experts installed")
        with gr.Tab("Play"):
            with gr.Row():
                game = gr.Radio(list(LABEL), value="lunar", label="game")
                tag = gr.Checkbox(True, label="put the tag in the prompt")
                seed = gr.Number(9000, label="game seed", precision=0)
                go = gr.Button("Play", variant="primary")
            with gr.Row():
                screen = gr.Image(label="game", height=400)
                status = gr.Markdown()
            go.click(play, [game, tag, experts, seed], [screen, status])
        with gr.Tab("Text"):
            text = gr.Textbox("The capital of Thailand is", label="any text")
            run = gr.Button("Compare", variant="primary")
            res = gr.Markdown()
            run.click(compare, [text, experts], res)
        with gr.Tab("Proof"):
            check = gr.Button("Check the weights", variant="primary")
            pres = gr.Markdown()
            check.click(proof, [experts], pres)
        gr.Markdown("Idea from [Wisp: a language for Weight Space Programming](https://github.com/centillex-labs/wisp)"
                    " by Ajarn Chanwit Kaewkasi · code: gym-wsp")
    ui.launch(server_name="127.0.0.1", server_port=args.port, share=args.share)


if __name__ == "__main__":
    main()
