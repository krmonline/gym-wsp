const { seg, eo, ei, eio, eob, lerp, TextFx } = kit;
kit.scene('gate', {
  init(kit) {
    const gx = 1040;
    kit.stage.append(kit.h('<div class="ground"><div class="layer gate-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' +
      '<path d="M120 640 H1800" style="stroke:var(--mid);stroke-width:4;stroke-dasharray:3 14;stroke-linecap:round"/>' +
      '<path d="M120 880 H1800" style="stroke:var(--mid);stroke-width:4;stroke-dasharray:3 14;stroke-linecap:round"/>' +
      '<rect x="' + (gx - 26) + '" y="470" width="52" height="290" rx="8" style="fill:var(--deep)"/>' +
      '<rect x="' + (gx - 44) + '" y="750" width="88" height="22" rx="6" style="fill:var(--second)"/>' +
      '<g class="gate-arm" transform="translate(' + gx + ' 500)"><rect x="-14" y="-14" width="330" height="28" rx="12" style="fill:var(--accent)"/>' +
      [60, 140, 220].map((x) => '<rect x="' + x + '" y="-14" width="36" height="28" style="fill:var(--ground)"/>').join('') + '<circle r="20" style="fill:var(--second)"/></g>' +
      '</svg>' +
      '<div class="chip gate-g" style="left:0;top:604px;font-size:36px">3 28 -5 -12 1 0 0 0:</div>' +
      '<div class="chip gate-a" style="left:1480px;top:604px;font-size:36px;border-color:var(--main);color:var(--main)">→ "2"</div>' +
      '<div class="chip gate-x" style="left:0;top:844px;font-size:36px">The capital of France is</div>' +
      '<div class="tag gate-xo" style="left:1320px;top:950px;color:var(--ink)">passes through unchanged</div>' +
      '<div class="chip gate-f" style="left:' + (gx - 250) + 'px;top:360px;font-size:32px;box-shadow:none;border-style:dashed">SiLU(g·x) × (u·x)</div>' +
      '<div class="words" style="left:110px;top:80px;width:900px"><h2 class="line">Gate neurons</h2><p class="sub gate-sub">Add 4 neurons to layer 30; gate g opens only on game prompts</p></div>' +
      '<div class="words gate-res" style="right:110px;top:80px;align-items:flex-end;gap:6px"><div class="big" style="font-size:120px">14/20</div><p class="sub">landed (fresh games 21/50)</p><p class="sub" style="color:var(--main)">text unchanged 99.8%</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.gate-cam'), arm: q('.gate-arm'), g: q('.gate-g'), a: q('.gate-a'), x: q('.gate-x'), xo: q('.gate-xo'), f: q('.gate-f'),
      res: q('.gate-res'), line: q('.line'), sub: q('.gate-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.025, eio(seg(t, 0, 6))) + ')';
    const up = eob(seg(t, 1.3, 1.9), 1.5) * (1 - eio(seg(t, 2.8, 3.3)));
    this.arm.setAttribute('transform', 'translate(1040 500) rotate(' + lerp(0, -72, up).toFixed(2) + ')');
    const gm = seg(t, 0.4, 2.6);
    this.g.style.transform = 'translateX(' + lerp(120, 1300, eio(gm)).toFixed(1) + 'px)';
    this.g.style.opacity = eo(seg(t, 0.4, 0.7)) * (1 - eo(seg(t, 2.3, 2.6)));
    this.a.style.opacity = eo(seg(t, 2.4, 2.7));
    this.a.style.transform = 'scale(' + lerp(0.8, 1, eob(seg(t, 2.4, 2.9), 1.6)) + ')';
    this.x.style.transform = 'translateX(' + lerp(120, 1200, eio(seg(t, 2.6, 4.6))).toFixed(1) + 'px)';
    this.x.style.opacity = eo(seg(t, 2.6, 2.9));
    this.xo.style.opacity = eo(seg(t, 4.4, 4.8));
    this.f.style.opacity = eo(seg(t, 0.9, 1.3));
    this.res.style.opacity = eo(seg(t, 4.6, 5.0));
    this.res.style.transform = 'translateY(' + lerp(24, 0, eob(seg(t, 4.6, 5.2), 1.5)) + 'px)';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
