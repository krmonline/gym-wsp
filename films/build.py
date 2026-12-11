#!/usr/bin/env python3
"""Build one self-contained HTML per film from films/src/<film>/ (film.json, shared.js, scene-*.js, extra.css).

  python films/build.py            # writes films/<film>.html for every film, and films/index.html
Open the HTML in a browser: space = play/pause, ← → = previous/next scene, f = full screen.
Fonts come from Google Fonts when online; offline the browser's own faces are used.
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
# Where the idea comes from: shown under every film and on the index page.
CREDITS = [
    ("Wisp: a language for Weight Space Programming", "https://github.com/centillex-labs/wisp", "Ajarn Chanwit Kaewkasi"),
]
_link = lambda t, u: f'<a href="{u}" target="_blank" rel="noopener">“{html.escape(t)}”</a>'
CREDIT_HTML = f"Idea from {_link(*CREDITS[0][:2])} by {html.escape(CREDITS[0][2])}"
# The same credits as a still card at the end of a rendered video (links cannot be clicked there, so the URL is spelled out).
CREDIT_CARD = "".join(f'<p><b>{html.escape(t)}</b></p><p class="who">{w}{html.escape(a)}</p><p class="url">{u}</p>'
                      for (t, u, a), w in zip(CREDITS, ("by ",)))

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=IBM+Plex+Sans+Thai:wght@400;500;700&family=Prompt:wght@500;700&display=swap" rel="stylesheet">
<style>
html,body {{ margin:0; height:100%; background:#1E2428; overflow:hidden; font-family:'IBM Plex Sans Thai',system-ui,sans-serif }}
#stage {{ position:absolute; left:0; top:0; width:1920px; height:1080px; transform-origin:0 0; overflow:hidden; background:#F4F1E8 }}
#stage .scene {{ position:absolute; inset:0; display:none; overflow:hidden }}
#ctl {{ position:fixed; left:0; right:0; bottom:0; height:56px; display:flex; align-items:center; gap:14px; padding:0 16px; color:#F4F1E8; background:#1E2428; font-size:15px; user-select:none }}
#play {{ width:40px; height:36px; border:0; border-radius:8px; background:#1F6470; color:#F4F1E8; font-size:16px; cursor:pointer }}
#bar {{ position:relative; flex:1; height:10px; border-radius:5px; background:#3a4248; cursor:pointer }}
#fill {{ position:absolute; left:0; top:0; bottom:0; border-radius:5px; background:#E0892B }}
#marks .mark {{ position:absolute; top:-4px; width:2px; height:18px; background:#F4F1E8; opacity:.5 }}
#endcard {{ position:absolute; inset:0; z-index:5; opacity:0; pointer-events:none; display:flex; flex-direction:column; justify-content:center; padding:0 160px; gap:18px;
  background:#F4F1E8; color:#1E2428; font-family:'IBM Plex Sans Thai',system-ui,sans-serif }}
#endcard h2 {{ margin:0 0 30px; font:700 64px/1.25 'Prompt',system-ui,sans-serif; color:#1F6470 }}
#endcard p {{ margin:0; font-size:36px; line-height:1.4 }} #endcard .who {{ color:#6b6f68; font-size:30px }} #endcard .url {{ font-family:'DM Mono',monospace; font-size:28px; color:#1F6470 }}
body.render #ctl, body.render #credit {{ display:none }}
#credit {{ position:fixed; left:0; right:0; bottom:56px; height:24px; line-height:24px; padding:0 16px; font-size:12px; color:#c9c4b6; background:#1E2428; white-space:nowrap; overflow:hidden; text-overflow:ellipsis }}
#label {{ min-width:330px; white-space:nowrap; font-variant-numeric:tabular-nums }}
a {{ color:#F4F1E8 }}
{css}
</style></head><body>
<div id="stage"><div id="endcard"><h2>{title}</h2><p>Based on the idea of Weight-Space Programming from:</p>{credit_text}</div></div>
<div id="ctl"><button id="play">❚❚</button><div id="bar"><div id="fill"></div><div id="marks"></div></div><span id="label"></span>{source}<a href="index.html">All</a></div>
<div id="credit">{credit}</div>
<script>
{player}
</script>
<script>
{shared}
</script>
{scenes}
<script>startFilm({film});</script>
</body></html>
"""


def source_link(film):
    u = film.get("source")
    return f'<a href="{u}" target="_blank" rel="noopener">Original (Motion, Thai)</a>' if u else ""


def build(d):
    film = json.loads((d / "film.json").read_text())
    css = (SRC / "base.css").read_text() + ((d / "extra.css").read_text() if (d / "extra.css").exists() else "")
    scenes = "\n".join(
        "<script>(function () {\n" + (d / f"scene-{s['id']}.js").read_text() + "\n})();</script>" for s in film["scenes"]
    )
    out = PAGE.format(title=html.escape(film["title"]), css=css, player=(SRC / "player.js").read_text(),
                      shared=(d / "shared.js").read_text(), scenes=scenes, film=json.dumps(film, ensure_ascii=False),
                      credit=CREDIT_HTML, source=source_link(film), credit_text=CREDIT_CARD)
    (ROOT / f"{d.name}.html").write_text(out)
    return film, sum(s["dur"] for s in film["scenes"])


DECK = "https://claude.ai/artifact/FbyRVZYNu4zSKembncoLLT"
# (page, video or None, title, note): replays recorded from the real games, paths relative to films/
REPLAYS = [
    ("../cartpole/cartpole_replay.html", "cartpole_replay.mp4", "CartPole", "before / after the weight edit"),
    ("../mountaincar/mountaincar_replay.html", "mountaincar_replay.mp4", "MountainCar", "before / after the weight edit"),
    ("../lunarlander/lunarlander_replay.html", "lunarlander_replay.mp4", "LunarLander", "teacher · student · prompt with named values"),
    ("../lunarlander/lunarlander_rl_replay.html", "lunarlander_rl_replay.mp4", "LunarLander + RL", "learns from the game score, no teacher"),
    ("../lunarlander/lunarlander_ga_replay.html", "lunarlander_ga_replay.mp4", "LunarLander + GA teacher", "a GA is the DAgger teacher"),
]
# (page, picture, title, note)
DIAGRAMS = [
    ("../lunarlander/teacher_student.html", "../lunarlander/teacher_student.png", "Teacher and student (DAgger)", "the student flies, the teacher labels every state"),
    ("../lunarlander/ridge_write.html", "../lunarlander/ridge_write.png", "Ridge writes into the weights", "F · C = D → U, V"),
    ("../lunarlander/layer30_where.html", "../lunarlander/layer30_where.png", "Where everything sits in layer 30", "gate · up · down · x"),
    ("../lunarlander/mlp_weights.html", "../lunarlander/mlp_weights.png", "The GA teacher's weights", "MLP 8→16→4 · 212 values"),
]
# The headline numbers: lunar lander, 50 fresh games (seeds 9000+)
RESULTS = [
    ("LLM, layer 30 edit (raw-number prompt)", "25/50"),
    ("LLM + prompt with named values (x=… y=…)", "35/50"),
    ("… after adding RL (no teacher)", "31/50"),
    ("Heuristic teacher alone", "43/50"),
    ("PSO teacher", "19/50"),
    ("GA teacher (MLP, 212 values)", "45/50"),
    ("LLM taught by the GA teacher", "41/50 · no crashes"),
]


def portal(rows):
    films = "".join(
        f'<div class="card"><a class="t" href="{n}.html">{html.escape(t)}</a><div class="m">{k} scenes · {s:g} s</div>'
        f'<div class="l"><a href="{n}.mp4">MP4</a>{src}</div></div>' for _, n, t, k, s, src in rows)
    reps = "".join(
        f'<div class="card"><a class="t" href="{pg}">{html.escape(t)}</a><div class="m">{html.escape(note)}</div>'
        f'<div class="l"><a href="{pg}">Open replay</a>' + (f'<a href="{v}">MP4</a>' if v and (ROOT / v).exists() else "") + "</div></div>"
        for pg, v, t, note in REPLAYS)
    pics = "".join(
        f'<a class="pic" href="{pg}"><img src="{img}" alt="" loading="lazy"><b>{html.escape(t)}</b><span>{html.escape(note)}</span></a>'
        for pg, img, t, note in DIAGRAMS)
    res = "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td></tr>" for a, b in RESULTS)
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>gym-wsp</title>'
        '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;700&family=IBM+Plex+Sans+Thai:wght@400;700&display=swap" rel="stylesheet">'
        '<style>body{margin:0;padding:56px 64px;max-width:1240px;background:#F4F1E8;color:#1E2428;font:18px/1.6 "IBM Plex Sans","IBM Plex Sans Thai",system-ui,sans-serif}'
        'h1{color:#1F6470;margin:0 0 4px}h2{margin:44px 0 14px;font-size:22px}p.lead{color:#555;margin:0}a{color:#1F6470;font-weight:700}'
        '.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:14px}'
        '.card{background:#fff;border:1px solid #E2DDCF;border-radius:10px;padding:14px 16px}.card .t{text-decoration:none;font-size:19px}'
        '.m{color:#777;font-size:15px;margin:2px 0 8px}.l a{margin-right:14px;font-size:15px}'
        '.deck{display:flex;align-items:center;gap:18px;background:#1F6470;color:#fff;border-radius:10px;padding:18px 22px}'
        '.deck a{color:#fff;font-size:20px}.deck span{opacity:.8;font-size:15px}'
        '.pic{display:flex;flex-direction:column;background:#fff;border:1px solid #E2DDCF;border-radius:10px;padding:10px;text-decoration:none;color:#1E2428}'
        '.pic img{width:100%;height:160px;object-fit:contain;background:#FAF8F2;border-radius:6px;margin-bottom:8px}.pic b{color:#1F6470}.pic span{color:#777;font-size:15px;font-weight:400}'
        'table{border-collapse:collapse;background:#fff;border:1px solid #E2DDCF;border-radius:10px}td{padding:8px 18px;border-top:1px solid #EEE9DC}'
        'td:last-child{font-weight:700;text-align:right;font-variant-numeric:tabular-nums}.note{color:#777;font-size:15px}'
        '.lang{float:right;font-size:15px}</style></head><body>'
        '<a class="lang" href="../docs/th/index.html" lang="th">ภาษาไทย</a>'
        '<h1>gym-wsp: a 135M LLM plays games by adding weights</h1>'
        '<p class="lead">SmolLM2-135M-Instruct plays Gymnasium games (CartPole, MountainCar, LunarLander). New neurons are written into its weights '
        'in closed form (ridge regression) instead of being trained with gradients.</p>'
        f'<h2>Slides</h2><div class="deck"><a href="{DECK}" target="_blank" rel="noopener">Slide deck (Thai, on claude.ai)</a>'
        '<span>17 slides: the idea · where x comes from · ridge · teacher and student · RL · GA · lessons (private on claude.ai)</span></div>'
        f'<h2>Explainer films (play in the browser, or watch the MP4)</h2><div class="grid">{films}</div>'
        f'<h2>Replays of real games</h2><div class="grid">{reps}</div>'
        f'<h2>Diagrams</h2><div class="grid">{pics}</div>'
        f'<h2>Main results · LunarLander, successful landings in 50 fresh games (seeds 9000+)</h2><table>{res}</table>'
        '<p class="note">Per-game MoE: the router separates the games from each other cleanly, but still needs to separate them better from ordinary text (moe/router_probe.py).</p>'
        f'<h2>Credits: where the idea of Weight-Space Programming comes from</h2><p>{CREDIT_HTML}.</p>'
        '<p class="note">Film keys: space = play/pause · ← → = previous/next scene · f = full screen</p></body></html>')


def main():
    rows = []
    for d in sorted(p for p in SRC.iterdir() if (p / "film.json").exists()):
        film, total = build(d)
        rows.append((film.get("order", 9), d.name, film["title"], len(film["scenes"]), total, source_link(film)))
        print(f"films/{d.name}.html  {len(film['scenes'])} scenes, {total:g} s")
    rows.sort()
    (ROOT / "index.html").write_text(portal(rows))
    print("films/index.html")


if __name__ == "__main__":
    main()
