const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('write', {
  init(kit) {
    const band = (cls, y, c) => '<g class="' + cls + '"><rect x="860" y="' + y + '" width="340" height="34" rx="6" style="fill:var(--' + c + ')"/><rect x="860" y="' + y + '" width="340" height="8" rx="4" style="fill:var(--ground);opacity:.35"/></g>';
    const wire = (d) => '<path class="write-wire" d="' + d + '" pathLength="1" style="fill:none;stroke:var(--second);stroke-width:5;stroke-linecap:round;stroke-dasharray:1 1"/>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer write-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' +
        '<g class="write-dim" transform="translate(170 930)">' + W.model('write-model', 280) + '</g>' +
        '<g transform="translate(860 130)">' + W.matrix('write-head', 340, 820) + '</g>' +
        band('write-b1', 214, 'main') + band('write-b0', 262, 'accent') +
        wire('M1330 231 C1270 231 1260 231 1206 231') + wire('M1330 331 C1270 331 1250 279 1206 279') +
      '</svg>' +
      '<div class="tag" style="left:780px;top:208px;color:var(--main)">"1"</div>' +
      '<div class="tag" style="left:780px;top:256px;color:var(--accent)">"0"</div>' +
      '<div class="tag write-lock" style="left:170px;top:968px;color:var(--ink)">30 layers · untouched</div>' +
      '<div class="tag" style="left:860px;top:968px;color:var(--ink)">lm_head · 49,152 rows</div>' +
      '<div class="chip write-c1" style="left:1340px;top:200px;font-size:36px;border-color:var(--main)">+ a × gain/2</div>' +
      '<div class="chip write-c0" style="left:1340px;top:300px;font-size:36px;border-color:var(--accent)">− a × gain/2</div>' +
      '<div class="words write-eq" style="left:1300px;top:480px;width:560px"><p class="sub mono" style="font-size:36px">score("1") − score("0")</p><p class="sub mono" style="font-size:44px;color:var(--main);font-weight:700">= gain × (a·h + b)</p><p class="sub" style="font-size:32px">formula says right → "1" · left → "0"</p></div>' +
      '<div class="words" style="left:110px;top:90px;width:680px"><h2 class="line">Write it into lm_head</h2><p class="sub write-sub">Only 2 of 49,152 rows change</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.write-cam'), dim: q('.write-dim'), b1: q('.write-b1'), b0: q('.write-b0'), wires: [...kit.stage.querySelectorAll('.write-wire')],
      c1: q('.write-c1'), c0: q('.write-c0'), eq: q('.write-eq'), lock: q('.write-lock'), line: q('.line'), sub: q('.write-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1.0, 1.03, eio(seg(t, 0, 5))) + ')';
    this.dim.style.opacity = lerp(1, 0.4, eio(seg(t, 0.4, 1.2)));
    this.lock.style.opacity = eo(seg(t, 0.8, 1.2));
    [this.c1, this.c0].forEach((c, i) => { const a = eob(seg(t, 1.2 + i * 0.3, 1.7 + i * 0.3), 1.6); c.style.opacity = eo(seg(t, 1.2 + i * 0.3, 1.5 + i * 0.3)); c.style.transform = 'translateX(' + lerp(60, 0, a) + 'px)'; });
    this.wires.forEach((w, i) => { w.style.strokeDashoffset = 1 - eio(seg(t, 1.7 + i * 0.3, 2.1 + i * 0.3)); });
    [this.b1, this.b0].forEach((b, i) => { const a = eo(seg(t, 2.1 + i * 0.3, 2.5 + i * 0.3)); b.style.opacity = a * (0.85 + 0.15 * Math.sin(t * 2.2)); });
    this.eq.style.opacity = eo(seg(t, 2.8, 3.3));
    this.eq.style.transform = 'translateY(' + lerp(26, 0, eo(seg(t, 2.8, 3.4))) + 'px)';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
