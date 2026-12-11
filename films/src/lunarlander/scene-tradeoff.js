const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('tradeoff', {
  init(kit) {
    const px = 1240, py = 560, L = 440;
    this.g = { px, py, L };
    const pan = (c) => '<g class="' + c + '"><path d="M-120 0 L0 -150 L120 0" style="fill:none;stroke:var(--mid);stroke-width:3"/><path d="M-150 0 H150 Q130 46 0 50 Q-130 46 -150 0 Z" style="fill:var(--soft);stroke:var(--second);stroke-width:5"/></g>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer tradeoff-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' +
      '<path d="M' + (px - 130) + ' 1000 L' + (px - 30) + ' ' + py + ' H' + (px + 30) + ' L' + (px + 130) + ' 1000 Z" style="fill:var(--main)"/>' +
      '<rect x="' + (px - 220) + '" y="990" width="440" height="22" rx="6" style="fill:var(--second)"/>' +
      '<g class="tradeoff-beam"><rect x="' + (-L - 20) + '" y="-12" width="' + (2 * L + 40) + '" height="24" rx="10" style="fill:var(--second)"/><circle r="22" style="fill:var(--accent)"/></g>' +
      pan('tradeoff-pl') + pan('tradeoff-pr') + '</svg>' +
      '<div class="card tradeoff-cl" style="left:0;top:0;width:260px;align-items:center;gap:0;padding:14px 20px"><p class="tag" style="position:relative">game</p><p class="big tradeoff-vl" style="font-size:72px">11/20</p></div>' +
      '<div class="card tradeoff-cr" style="left:0;top:0;width:260px;align-items:center;gap:0;padding:14px 20px"><p class="tag" style="position:relative">text kept</p><p class="big tradeoff-vr" style="font-size:72px;color:var(--accent)">3.6%</p></div>' +
      '<div class="words" style="left:110px;top:80px;width:1200px"><h2 class="line">lm_head: the game or the text</h2><p class="sub tradeoff-sub">A linear edit cannot switch itself off on ordinary text</p></div>' +
      '<div class="chip tradeoff-m1" style="left:110px;top:340px;font-size:36px">No constraints</div>' +
      '<div class="chip tradeoff-m2" style="left:110px;top:340px;font-size:36px;border-color:var(--main);color:var(--main)">Constraints ×1</div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.tradeoff-cam'), beam: q('.tradeoff-beam'), pl: q('.tradeoff-pl'), pr: q('.tradeoff-pr'), cl: q('.tradeoff-cl'), cr: q('.tradeoff-cr'),
      vl: q('.tradeoff-vl'), vr: q('.tradeoff-vr'), m1: q('.tradeoff-m1'), m2: q('.tradeoff-m2'), line: q('.line'), sub: q('.tradeoff-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 6))) + ')';
    const { px, py, L } = this.g;
    const flip = eob(seg(t, 3.0, 4.0), 1.5);
    const th = (lerp(-11 * eob(seg(t, 0.4, 1.4), 1.6), 11, flip) + 0.6 * Math.sin(t * 2.1)) * Math.PI / 180;
    this.beam.setAttribute('transform', 'translate(' + px + ' ' + py + ') rotate(' + (th * 180 / Math.PI).toFixed(2) + ')');
    const ends = [-1, 1].map((s) => [px + s * L * Math.cos(th), py + s * L * Math.sin(th)]);
    [[this.pl, this.cl], [this.pr, this.cr]].forEach(([p, c], i) => {
      const [x, y] = ends[i];
      p.setAttribute('transform', 'translate(' + x.toFixed(1) + ' ' + (y + 160).toFixed(1) + ')');
      c.style.transform = 'translate(' + (x - 150).toFixed(1) + 'px,' + (y + 160 - 175).toFixed(1) + 'px)';
    });
    const swap = t >= 3.25;
    this.vl.textContent = swap ? '5/20' : '11/20';
    this.vr.textContent = swap ? '77.8%' : '3.6%';
    this.vl.style.color = swap ? 'var(--accent)' : 'var(--main)';
    this.vr.style.color = swap ? 'var(--main)' : 'var(--accent)';
    const dip = 1 - 0.85 * Math.sin(Math.PI * seg(t, 3.0, 3.5));
    this.vl.style.opacity = this.vr.style.opacity = dip;
    this.m1.style.opacity = eo(seg(t, 0.5, 0.8)) * (1 - eo(seg(t, 2.9, 3.2)));
    this.m2.style.opacity = eo(seg(t, 3.2, 3.5));
    this.m2.style.transform = 'translateY(' + lerp(16, 0, eo(seg(t, 3.2, 3.7))) + 'px)';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
