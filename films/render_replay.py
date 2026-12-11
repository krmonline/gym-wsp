#!/usr/bin/env python3
"""Record a game replay page (cartpole/cartpole_replay.html, ...) to MP4 at real speed, with a fake clock.

Playwright's clock drives the page's setInterval / requestAnimationFrame, so every frame is captured exactly
whatever the machine's speed. Recording stops once the picture has not changed for --hold seconds.

  python films/render_replay.py            # all three replays -> films/<game>_replay.mp4
  python films/render_replay.py cartpole
  python films/render_replay.py lunarlander/lunarlander_rl_replay.html     # any replay page -> films/<name>.mp4
"""
import argparse
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

GYM = Path(__file__).resolve().parent.parent
# area to film: from the title down to the bottom of the game canvases
AREA = {"cartpole": ".row", "mountaincar": ".row", "lunarlander": "#grid"}


def record(page, game, fps, hold, limit, crf):
    src = GYM / game if game.endswith(".html") else GYM / game / f"{game}_replay.html"
    game = src.parent.name
    page.clock.install()
    page.goto(src.as_uri())
    page.wait_for_load_state("load")
    page.evaluate("document.fonts.ready")
    page.clock.pause_at(page.evaluate("Date.now()") + 1000)   # time moves only by run_for below
    # union of the title and the game cards (the area to film)
    box = page.evaluate("""sel => {
      const r = [...document.querySelectorAll('h1, h1 + p, ' + sel + ' > *')].map(e => e.getBoundingClientRect());
      const x0 = Math.min(...r.map(b => b.left)), y0 = Math.min(...r.map(b => b.top));
      const x1 = Math.max(...r.map(b => b.right)), y1 = Math.max(...r.map(b => b.bottom));
      return [x0, y0, x1, y1];
    }""", AREA[game])
    x0, y0 = max(0, box[0] - 16), max(0, box[1] - 16)
    clip = {"x": x0, "y": y0, "width": box[2] + 16 - x0, "height": box[3] + 16 - y0}
    out = GYM / "films" / f"{src.stem}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
                           "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), "-preset", "medium",
                           "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    prev, same, n = None, 0, 0
    while n < limit * fps:
        img = page.screenshot(type="png", clip=clip)
        ff.stdin.write(img)
        n += 1
        same = same + 1 if img == prev else 0
        if same >= hold * fps:
            break
        prev = img
        page.clock.run_for(1000 / fps)
    ff.stdin.close()
    ff.wait()
    print(f"{out}  {n / fps:.1f} s")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("games", nargs="*", default=list(AREA))
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--hold", type=float, default=3.0, help="stop after the picture is still this long (s)")
    p.add_argument("--limit", type=float, default=120.0, help="longest video (s)")
    p.add_argument("--crf", type=int, default=18)
    args = p.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for game in args.games:
            page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
            record(page, game, args.fps, args.hold, args.limit, args.crf)
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
