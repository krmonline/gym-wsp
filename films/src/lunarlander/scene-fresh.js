const { seg, eo, eio, eob, lerp, TextFx } = kit;
// Real scores, seeds 9000-9049, in seed order (try_edit.py).
const FRESH_MODEL = [262,249,267,-42,227,266,251,281,264,280,19,26,285,301,14,25,254,-29,281,273,-232,293,302,289,255,247,254,279,31,254,294,275,263,26,271,266,236,304,-221,268,-158,220,253,272,268,285,44,296,42,240];
const FRESH_TEACHER = [252,306,283,191,-23,299,274,269,261,283,241,266,43,239,258,188,262,46,279,273,295,307,312,302,257,269,-257,277,215,252,294,307,258,270,293,274,222,227,316,267,-173,250,249,298,254,287,258,231,302,248];
kit.scene('fresh', {
  init(kit) {
    const grid = (cls, x, y, sc) => '<g class="' + cls + '">' + sc.map((s, i) => {
      const cx = x + (i % 10) * 50, cy = y + Math.floor(i / 10) * 50;
      if (s >= 200) return '<circle cx="' + cx + '" cy="' + cy + '" r="17" style="fill:var(--main)"/>';
      if (s < 0) return '<path d="M' + (cx - 12) + ' ' + (cy - 12) + ' l24 24 m0 -24 l-24 24" style="stroke:var(--accent);stroke-width:7;stroke-linecap:round"/>';
      return '<circle cx="' + cx + '" cy="' + cy + '" r="14" style="fill:none;stroke:var(--mid);stroke-width:5"/>';
    }).join('') + '</g>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer fresh-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + grid('fresh-m', 330, 470, FRESH_MODEL) + grid('fresh-t', 1130, 470, FRESH_TEACHER) + '</svg>' +
      '<div class="words" style="left:310px;top:360px;width:520px"><p class="sub" style="font-weight:700;color:var(--second)">model L20 + L30</p></div>' +
      '<div class="words" style="left:1110px;top:360px;width:520px"><p class="sub" style="font-weight:700;color:var(--second)">teacher (heuristic)</p></div>' +
      '<div class="words fresh-nm" style="left:310px;top:740px"><div class="big" style="font-size:120px">37/50</div></div>' +
      '<div class="words fresh-nt" style="left:1110px;top:740px"><div class="big" style="font-size:120px;color:var(--second)">43/50</div></div>' +
      '<div class="words fresh-leg" style="left:310px;bottom:60px;width:1400px;flex-direction:row;gap:40px"><p class="tag" style="position:relative">● landed (≥200)</p><p class="tag" style="position:relative;color:var(--ink)">○ not landed</p><p class="tag" style="position:relative;color:var(--accent)">× crashed (&lt;0)</p></div>' +
      '<div class="words" style="left:110px;top:80px;width:1600px"><h2 class="line">Fresh, unseen games</h2><p class="sub fresh-sub">seeds 9000–9049, the same games on both sides · about 86% of the teacher</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.fresh-cam'), m: [...q('.fresh-m').children], tt: [...q('.fresh-t').children], nm: q('.fresh-nm'), nt: q('.fresh-nt'), leg: q('.fresh-leg'), line: q('.line'), sub: q('.fresh-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.025, eio(seg(t, 0, 5.5))) + ')';
    [this.m, this.tt].forEach((list) => list.forEach((el, i) => {
      const t0 = 0.8 + i * 0.045;
      el.style.opacity = eo(seg(t, t0, t0 + 0.2));
    }));
    [this.nm, this.nt].forEach((el, i) => {
      el.style.opacity = eo(seg(t, 3.2 + i * 0.25, 3.5 + i * 0.25));
      el.style.transform = 'translateY(' + lerp(20, 0, eob(seg(t, 3.2 + i * 0.25, 3.8 + i * 0.25), 1.5)) + 'px)';
    });
    this.leg.style.opacity = eo(seg(t, 1.2, 1.6));
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.5, 1.0));
  },
});
