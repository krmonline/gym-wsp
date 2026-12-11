#!/usr/bin/env python3
"""Render a film HTML (from build.py) to MP4, frame by frame, with the installed Google Chrome and ffmpeg.

  pip install playwright            # uses the installed Chrome (channel="chrome"); no browser download needed
  python films/render.py                       # every film -> films/<film>.mp4
  python films/render.py lunarlander --fps 30
The video has no sound. A credit card is held for --tail seconds after the film ends.
"""
import argparse
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def render(page, name, fps, tail, crf):
    page.goto((ROOT / f"{name}.html").as_uri() + "?render")
    page.wait_for_function("window.__film && document.fonts.status === 'loaded'", timeout=30000)
    page.wait_for_timeout(500)
    total = page.evaluate("window.__film.total")
    n = int(round((total + tail) * fps))
    out = ROOT / f"{name}.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), "-preset", "medium",
                           "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    stage = page.locator("#stage")
    for i in range(n):
        page.evaluate("t => window.__film.seek(t)", i / fps)
        ff.stdin.write(stage.screenshot(type="jpeg", quality=95, animations="disabled"))
        if i % (fps * 10) == 0:
            print(f"  {name}: {i / fps:5.1f} / {total + tail:.1f} s", flush=True)
    ff.stdin.close()
    ff.wait()
    print(f"{out}  {n} frames, {(total + tail):.1f} s")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("films", nargs="*", default=["cartpole", "mountaincar", "lunarlander"])
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--tail", type=float, default=4.0, help="seconds of credit card after the film")
    p.add_argument("--crf", type=int, default=18)
    args = p.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        for name in args.films:
            render(page, name, args.fps, args.tail, args.crf)
        browser.close()


if __name__ == "__main__":
    main()
