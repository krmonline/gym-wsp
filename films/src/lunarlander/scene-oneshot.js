const { seg, eo, ei, eio, eob, lerp, TextFx } = kit;
kit.scene('oneshot', {
  init(kit) {
    let dust = '<g class="oneshot-dust">';
    for (let i = 0; i < 7; i++) dust += '<circle style="fill:var(--soil-line)"/>';
    dust += '</g>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer oneshot-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + W.terrain('oneshot-t', 1380, 900, 3) +
      '<path class="oneshot-trail" style="fill:none;stroke:var(--accent);stroke-width:4;stroke-dasharray:4 14;stroke-linecap:round"/>' + dust +
      '<g class="oneshot-pos">' + W.lander('oneshot-l', 1.15) + '</g></svg>' +
      '<div class="words" style="left:110px;top:80px;width:980px"><h2 class="line">One-shot edit: crashes</h2><p class="sub oneshot-sub">One ridge solve on teacher data: 91% agreement with the teacher</p><p class="sub oneshot-sub2">Flying on its own, it meets states the teacher never visited: only 7–19% agreement</p></div>' +
      '<div class="words" style="right:110px;top:90px;align-items:flex-end"><div class="big oneshot-n" style="color:var(--accent)">0/10</div><p class="sub">landed</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.oneshot-cam'), pos: q('.oneshot-pos'), main: q('.oneshot-l-main'), left: q('.oneshot-l-left'), right: q('.oneshot-l-right'),
      trail: q('.oneshot-trail'), dust: [...q('.oneshot-dust').children], n: q('.oneshot-n'), line: q('.line'), sub: q('.oneshot-sub'), sub2: q('.oneshot-sub2') });
    this.path = (f) => { const u = 1 - f; return [u * u * 1560 + 2 * u * f * 1500 + f * f * 1010, u * u * 250 + 2 * u * f * 520 + f * f * 905]; };
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.03, eio(seg(t, 0, 5))) + ')';
    const f = ei(seg(t, 0.2, 3.4)), hit = seg(t, 3.4, 3.9);
    const [x, y] = this.path(f);
    const tilt = lerp(-4, 64, f * f) + 14 * eob(hit, 1.8) * (hit > 0 ? 1 : 0);
    this.pos.setAttribute('transform', 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ') rotate(' + tilt.toFixed(2) + ')');
    const on = t < 3.4 ? 1 : 0;
    this.main.style.transform = 'scaleY(' + (on * (0.5 + 0.15 * Math.sin(t * 8))).toFixed(3) + ')';
    this.right.style.transform = 'scaleX(' + (on * (0.6 + 0.3 * Math.sin(t * 2.2))).toFixed(3) + ')';
    this.left.style.transform = 'scaleX(0)';
    let d = '';
    for (let i = 0; i <= 30; i++) { const p = this.path(f * i / 30); d += (i ? ' L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1); }
    this.trail.setAttribute('d', d);
    this.dust.forEach((c, i) => {
      const q = seg(t, 3.4 + i * 0.03, 4.6 + i * 0.05), a = (i / 6 - 0.5) * 2.4;
      c.setAttribute('cx', (1010 + Math.sin(a) * 140 * eo(q)).toFixed(1));
      c.setAttribute('cy', (905 - 60 * Math.sin(Math.PI * q) - 10 * Math.cos(a)).toFixed(1));
      c.setAttribute('r', (8 + 26 * eo(q)).toFixed(1));
      c.style.opacity = q > 0 ? (1 - q) * 0.8 : 0;
    });
    this.n.style.opacity = eo(seg(t, 3.6, 3.9));
    this.n.style.transform = 'scale(' + lerp(1.3, 1, eob(seg(t, 3.6, 4.1), 1.6)) + ')';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.7, 1.2));
    this.sub2.style.opacity = eo(seg(t, 1.9, 2.4));
  },
});
