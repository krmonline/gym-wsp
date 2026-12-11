const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('ridge', {
  init(kit) {
    const r = kit.rng(77), cx = 1350, cy = 600, ang = -38 * Math.PI / 180, nx = -Math.sin(ang), ny = Math.cos(ang);
    this.pts = [];
    let dots = '';
    for (let i = 0; i < 70; i++) {
      const x = 960 + r() * 780, y = 300 + r() * 600, side = (x - cx) * nx + (y - cy) * ny;
      if (Math.abs(side) < 26) { i--; continue; }
      const up = side < 0;
      dots += '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="11" style="fill:var(--' + (up ? 'main' : 'accent') + ');stroke:var(--ground);stroke-width:3"/>';
      this.pts.push(r() * 0.9);
    }
    kit.stage.append(kit.h('<div class="ground"><div class="layer ridge-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' +
        '<rect x="920" y="260" width="860" height="680" rx="16" style="fill:color-mix(in srgb, var(--ground) 80%, var(--soft));stroke:var(--faint);stroke-width:3"/>' +
        '<g class="ridge-dots">' + dots + '</g>' +
        '<g class="ridge-sep" transform="translate(1350 600)"><path d="M-520 0 H520" style="stroke:var(--second);stroke-width:7;stroke-linecap:round"/><path d="M-520 0 H520" style="stroke:var(--ground);stroke-width:2;stroke-dasharray:14 18"/></g>' +
      '</svg>' +
      '<div class="tag ridge-up" style="left:960px;top:290px;font-size:34px;color:var(--main)">right +1</div>' +
      '<div class="tag ridge-dn" style="left:1590px;top:870px;font-size:34px;color:var(--accent)">left −1</div>' +
      '<div class="chip ridge-f" style="left:1440px;top:420px;font-size:40px">a·h + b</div>' +
      '<div class="words" style="left:110px;top:90px;width:760px"><h2 class="line">A formula that reads the answer from h</h2><p class="sub ridge-sub">One equation solve, 0.01 s, no training loop</p></div>' +
      '<div class="words ridge-score" style="left:110px;top:600px;width:760px"><div class="big ridge-n">99.2%</div><p class="sub">match the teacher on held-out states</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.ridge-cam'), dots: [...kit.stage.querySelectorAll('.ridge-dots circle')], sep: q('.ridge-sep'), f: q('.ridge-f'),
      up: q('.ridge-up'), dn: q('.ridge-dn'), line: q('.line'), sub: q('.ridge-sub'), score: q('.ridge-score'), n: q('.ridge-n') });
  },
  render(t, kit) {
    this.cam.style.transform = 'scale(' + lerp(1.0, 1.025, eio(seg(t, 0, 5))) + ')';
    this.dots.forEach((d, i) => { const a = eob(seg(t, 0.2 + this.pts[i], 0.6 + this.pts[i]), 1.8); d.style.opacity = Math.min(1, a * 1.5); d.setAttribute('r', Math.max(0, 11 * a).toFixed(2)); });
    const s = eob(seg(t, 1.4, 2.6), 1.3), ang = lerp(12, -38, s);
    this.sep.setAttribute('transform', 'translate(1350 600) rotate(' + ang.toFixed(2) + ')');
    this.sep.style.opacity = eo(seg(t, 1.2, 1.5));
    this.f.style.opacity = eo(seg(t, 2.5, 2.9));
    this.f.style.transform = 'translateY(' + lerp(20, 0, eo(seg(t, 2.5, 3.0))) + 'px)';
    this.up.style.opacity = this.dn.style.opacity = eo(seg(t, 2.7, 3.1));
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
    this.score.style.opacity = eo(seg(t, 2.9, 3.3));
    this.score.style.transform = 'translateY(' + lerp(30, 0, eo(seg(t, 2.9, 3.5))) + 'px)';
    kit.count(this.n, t, 2.9, 3.9, { from: 50 });
  },
});
