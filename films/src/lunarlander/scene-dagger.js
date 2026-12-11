const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('dagger', {
  init(kit) {
    const cx = 1300, cy = 590, r = 300;
    this.c = { cx, cy, r };
    let rows = '<g class="dagger-rows">';
    for (let i = 0; i < 16; i++) rows += '<rect x="' + (cx - 70) + '" y="' + (cy + r + 60 - i * 12) + '" width="140" height="8" rx="3" style="fill:' + (i % 3 ? 'var(--mid)' : 'var(--accent)') + '"/>';
    rows += '</g>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer dagger-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' +
      '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" style="fill:none;stroke:var(--mid);stroke-width:5;stroke-dasharray:2 16;stroke-linecap:round"/>' +
      '<path class="dagger-arc" style="fill:none;stroke:var(--main);stroke-width:8;stroke-linecap:round"/>' +
      '<g transform="translate(' + cx + ' ' + (cy - r + 40) + ')"><g class="dagger-fly">' + W.lander('dagger-l', 0.62) + '</g></g>' + rows +
      '<circle class="dagger-dot" r="16" style="fill:var(--accent)"/></svg>' +
      '<div class="chip dagger-s1" style="left:' + (cx - 150) + 'px;top:' + (cy - r - 140) + 'px;font-size:34px">model flies</div>' +
      '<div class="chip dagger-s2" style="left:' + (cx + r + 30) + 'px;top:' + (cy - 40) + 'px;font-size:34px">teacher<br>labels</div>' +
      '<div class="chip dagger-s3" style="left:' + (cx + 110) + 'px;top:' + (cy + r - 10) + 'px;font-size:34px">append data</div>' +
      '<div class="chip dagger-s4" style="right:' + (1920 - cx + r + 30) + 'px;top:' + (cy - 40) + 'px;font-size:34px">new ridge</div>' +
      '<div class="words" style="left:' + (cx - 110) + 'px;top:' + (cy - 70) + 'px;width:220px;align-items:center;gap:0"><p class="tag" style="position:relative">round</p><div class="big dagger-n" style="font-size:110px">8</div></div>' +
      '<div class="words" style="left:110px;top:80px;width:620px"><h2 class="line">DAgger</h2><p class="sub dagger-sub">Let the model fly into its own mistakes, then have the teacher label them</p><p class="sub dagger-sub2">Each round is still one equation solve, no gradient</p></div>' +
      '<div class="words dagger-res" style="left:110px;bottom:110px;width:620px;gap:4px"><div class="big" style="font-size:130px">11/20</div><p class="sub">landed after 8 rounds (fresh games 30/50)</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.dagger-cam'), arc: q('.dagger-arc'), dot: q('.dagger-dot'), fly: q('.dagger-fly'), rows: [...q('.dagger-rows').children],
      st: [1, 2, 3, 4].map((i) => q('.dagger-s' + i)), n: q('.dagger-n'), res: q('.dagger-res'), line: q('.line'), sub: q('.dagger-sub'), sub2: q('.dagger-sub2') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.025, eio(seg(t, 0, 6.5))) + ')';
    const { cx, cy, r } = this.c;
    this.st.forEach((s, i) => { s.style.opacity = eo(seg(t, 0.4 + i * 0.3, 0.7 + i * 0.3)); s.style.transform = 'translateY(' + lerp(16, 0, eo(seg(t, 0.4 + i * 0.3, 0.9 + i * 0.3))) + 'px)'; });
    const laps = 8 * eio(seg(t, 1.6, 5.4));
    const round = Math.min(8, Math.floor(laps) + 1);
    this.n.textContent = String(round);
    const a = -Math.PI / 2 + (laps % 1) * Math.PI * 2;
    this.dot.setAttribute('cx', (cx + r * Math.cos(a)).toFixed(1));
    this.dot.setAttribute('cy', (cy + r * Math.sin(a)).toFixed(1));
    this.dot.style.opacity = eo(seg(t, 1.4, 1.7)) * (1 - eo(seg(t, 5.4, 5.7)));
    const a0 = -Math.PI / 2, a1 = a0 + Math.max(0.001, Math.min(laps, 0.999) * Math.PI * 2);
    const big = a1 - a0 > Math.PI ? 1 : 0;
    this.arc.setAttribute('d', 'M' + (cx + r * Math.cos(a0)).toFixed(1) + ' ' + (cy + r * Math.sin(a0)).toFixed(1) + ' A' + r + ' ' + r + ' 0 ' + big + ' 1 ' + (cx + r * Math.cos(a1)).toFixed(1) + ' ' + (cy + r * Math.sin(a1)).toFixed(1));
    this.arc.style.opacity = laps > 0 ? 0.35 : 0;
    const shown = Math.min(16, Math.floor(laps * 2));
    this.rows.forEach((rw, i) => { rw.style.opacity = i < shown ? 1 : 0; });
    this.fly.setAttribute('transform', 'rotate(' + (6 * Math.sin(t * 2.2)).toFixed(2) + ')');
    this.res.style.opacity = eo(seg(t, 5.3, 5.7));
    this.res.style.transform = 'translateY(' + lerp(24, 0, eob(seg(t, 5.3, 5.9), 1.5)) + 'px)';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
    this.sub2.style.opacity = eo(seg(t, 2.2, 2.7));
  },
});
