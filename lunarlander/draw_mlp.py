#!/usr/bin/env python3
"""Draw the weights of a GA/PSO teacher MLP (8 -> 16 -> 4) as an HTML page: network diagram + heatmaps.

  python draw_mlp.py ga_teacher.npz mlp_weights.html
Teal = positive weight, orange = negative; line width and colour strength grow with |w|.
"""
import sys

import numpy as np

from ga_teacher import unpack

IN = ["x", "y", "vx", "vy", "angle", "spin", "left leg", "right leg"]
OUT = ["nothing", "left engine", "main engine", "right engine"]
IN_S = ["x", "y", "vx", "vy", "ang", "spin", "legL", "legR"]
OUT_S = ["none", "left", "main", "right"]
POS, NEG = (31, 100, 112), (224, 137, 43)


def col(v, m):
    a = min(1.0, abs(v) / m)
    c = POS if v > 0 else NEG
    bg = (244, 241, 232)
    return "rgb(%d,%d,%d)" % tuple(round(bg[i] + (c[i] - bg[i]) * a) for i in range(3))


def heat(M, rows, cols, m, cell=46, title=""):
    h, w = M.shape
    lw = 110
    s = f'<svg width="{lw + w * cell + 10}" height="{40 + h * cell + 10}"><text x="0" y="18" class="t">{title}</text>'
    for j, c in enumerate(cols):
        s += f'<text x="{lw + j * cell + cell / 2}" y="34" text-anchor="middle" class="s">{c}</text>'
    for i in range(h):
        y = 40 + i * cell
        s += f'<text x="{lw - 8}" y="{y + cell / 2 + 5}" text-anchor="end" class="s">{rows[i]}</text>'
        for j in range(w):
            v = M[i, j]
            s += (f'<rect x="{lw + j * cell}" y="{y}" width="{cell - 2}" height="{cell - 2}" rx="4" fill="{col(v, m)}"><title>{rows[i]} → {cols[j]}: {v:+.2f}</title></rect>'
                  f'<text x="{lw + j * cell + cell / 2 - 1}" y="{y + cell / 2 + 4}" text-anchor="middle" class="n" fill="{"#fff" if abs(v) > m * 0.55 else "#333"}">{v:+.1f}</text>')
    return s + "</svg>"


def net(W1, b1, W2, b2, m):
    Wd, Hd = 830, 760
    xs = [120, 380, 640]
    ys = lambda n: [60 + (Hd - 120) * (k + 0.5) / n for k in range(n)]  # noqa: E731
    yi, yh, yo = ys(8), ys(16), ys(4)
    s = f'<svg width="{Wd}" height="{Hd}">'
    for layer, (A, ya, yb, xa, xb) in enumerate([(W1, yi, yh, xs[0], xs[1]), (W2, yh, yo, xs[1], xs[2])]):
        order = np.argsort(np.abs(A).ravel())               # strongest drawn last (on top)
        for f in order:
            i, j = divmod(int(f), A.shape[1])
            v = A[i, j]
            s += f'<line x1="{xa}" y1="{ya[i]:.1f}" x2="{xb}" y2="{yb[j]:.1f}" stroke="{col(v, m)}" stroke-width="{0.5 + 6 * abs(v) / m:.2f}" opacity=".9"/>'
    for k, y in enumerate(yi):
        s += f'<circle cx="{xs[0]}" cy="{y:.1f}" r="16" class="nd"/><text x="{xs[0] - 26}" y="{y + 6:.1f}" text-anchor="end" class="s">{IN[k]}</text>'
    for k, y in enumerate(yh):
        s += f'<circle cx="{xs[1]}" cy="{y:.1f}" r="12" class="nd" style="fill:{col(b1[k], m)}"><title>h{k + 1} bias {b1[k]:+.2f}</title></circle>'
    for k, y in enumerate(yo):
        s += f'<circle cx="{xs[2]}" cy="{y:.1f}" r="18" class="nd" style="fill:{col(b2[k], m)}"/><text x="{xs[2] + 28}" y="{y + 6:.1f}" class="s">{OUT[k]}</text>'
    for x, t in zip(xs, ["input 8", "hidden 16 (tanh)", "action 4"]):
        s += f'<text x="{x}" y="30" text-anchor="middle" class="t">{t}</text>'
    return s + "</svg>"


def main():
    src, out = sys.argv[1], sys.argv[2]
    w = np.load(src)["w"]
    W1, b1, W2, b2 = unpack(w)
    m = float(np.abs(w).max())
    hid = [f"h{k + 1}" for k in range(16)]
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>GA teacher MLP weights</title>
<style>body{{font-family:-apple-system,"Inter","Helvetica Neue",Arial,sans-serif;background:#F4F1E8;color:#1E2428;margin:28px}}
h1{{font-size:26px;margin:0 0 4px}}p{{margin:0 0 18px;color:#555}}.row{{display:flex;gap:36px;flex-wrap:wrap;align-items:flex-start}}
.t{{font:700 16px sans-serif;fill:#1E2428}}.s{{font:14px ui-monospace,monospace;fill:#333}}.n{{font:11px ui-monospace,monospace}}
.nd{{fill:#fff;stroke:#1E2428;stroke-width:2}}.k{{display:inline-block;width:14px;height:14px;border-radius:3px;vertical-align:-2px;margin:0 4px 0 12px}}</style></head><body>
<h1>GA teacher MLP weights ({w.size} values)</h1>
<p>8 → 16 → 4 · evolved from game score alone · landed 45/50 test games
<span class="k" style="background:{col(1, 1)}"></span>positive<span class="k" style="background:{col(-1, 1)}"></span>negative · darker/thicker = larger |w| (max {m:.1f}) · circle colour = bias</p>
<div class="row"><div>{net(W1, b1, W2, b2, m)}</div>
<div>{heat(W1.T, hid, IN_S, m, 42, "W1: input → hidden (128)")}</div>
<div>{heat(W2, hid, OUT_S, m, 42, "W2: hidden → action (64)")}</div></div></body></html>"""
    open(out, "w").write(html)
    print("wrote", out)


if __name__ == "__main__":
    main()
