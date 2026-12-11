const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('data', {
  init(kit) {
    // real MountainCar physics, driven like collect_states: teacher 75%, random 25%
    const r = kit.rng(7), pts = [];
    let x = -0.6 + 0.2 * r(), v = 0, n = 0, steps = 0;
    while (n < 3000) {
      const lab = Math.round(v * 1000) > 0 ? 2 : 0, rnd = r() < 0.25, a = rnd ? Math.floor(r() * 3) : lab;
      if (n % 4 === 0) pts.push({ x, v, lab, rnd: rnd && a !== lab });
      n++; steps++;
      v = Math.max(-0.07, Math.min(0.07, v + (a - 1) * 0.001 - 0.0025 * Math.cos(3 * x)));
      x = Math.max(-1.2, Math.min(0.6, x + v)); if (x <= -1.2 && v < 0) v = 0;
      if (x >= 0.5 || steps >= 200) { x = -0.6 + 0.2 * r(); v = 0; steps = 0; }
    }
    const X = (p) => 140 + (p + 1.2) / 1.8 * 720, Y = (s) => 645 - s / 0.07 * 290;
    let dots = '';
    pts.forEach((p) => {
      const c = p.lab === 2 ? 'var(--main)' : 'var(--accent)';
      dots += '<circle cx="' + X(p.x).toFixed(1) + '" cy="' + Y(p.v).toFixed(1) + '" r="6" style="' +
        (p.rnd ? 'fill:var(--ground);stroke:' + c + ';stroke-width:2.5' : 'fill:' + c) + '"/>';
    });
    this.n = pts.length;
    const rows = [['-52 3:', '2', '', '2'], ['-49 4:', '1', 'random', '2'], ['-47 2:', '2', '', '2'], ['-46 -1:', '0', '', '0'], ['-50 -5:', '2', 'random', '0']];
    const cell = (s, w, st) => '<span style="display:inline-block;width:' + w + 'px;' + (st || '') + '">' + s + '</span>';
    const col = (l) => l === '2' ? 'var(--main)' : 'var(--accent)';
    let table = '<div class="tag" style="position:relative;font-size:28px;color:var(--ink)">' + cell('prompt', 210) + cell('h from model', 270) + cell('pressed', 200) + cell('teacher', 160) + '</div>';
    rows.forEach((w) => {
      table += '<div class="mono data-row" style="font-size:36px;line-height:58px;border-top:2px solid var(--soft)">' +
        cell(w[0], 210) + cell('[576 values]', 270, 'font-size:28px;color:var(--mid)') +
        cell(w[1] + (w[2] ? ' <span style="font-size:26px">' + w[2] + '</span>' : ''), 200, w[2] ? 'color:var(--faint);text-decoration:line-through' : '') +
        cell('"' + w[3] + '"', 160, 'font-weight:700;color:' + col(w[3])) + '</div>';
    });
    kit.stage.append(kit.h('<div class="ground"><div class="layer data-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' +
        '<rect x="110" y="330" width="780" height="630" rx="16" style="fill:color-mix(in srgb, var(--ground) 80%, var(--soft));stroke:var(--faint);stroke-width:3"/>' +
        '<line x1="130" x2="870" y1="645" y2="645" style="stroke:var(--second);stroke-width:3;stroke-dasharray:12 10"/>' +
        '<g class="data-dots">' + dots + '</g></svg>' +
      '<div class="tag data-ax" style="left:130px;top:345px;font-size:28px;color:var(--main)">velocity &gt; 0 → answer "2"</div>' +
      '<div class="tag data-ax" style="left:130px;top:905px;font-size:28px;color:var(--accent)">velocity &lt; 0 → answer "0"</div>' +
      '<div class="tag data-ax" style="left:700px;top:655px;font-size:26px;color:var(--ink)">position →</div>' +
      '<div class="tag data-leg" style="left:110px;top:985px;font-size:28px;color:var(--ink)">● teacher  ○ random 25%  · colour = answer</div>' +
      '<div class="words" style="left:960px;top:340px;width:860px;gap:0">' + table + '</div>' +
      '<p class="sub data-note" style="position:absolute;left:960px;top:720px;width:860px;margin:0;font-size:30px">Random press, but the teacher’s answer is kept</p>' +
      '<div class="words" style="left:960px;top:800px;width:860px;gap:4px"><div class="big data-n">0</div><p class="sub" style="font-size:30px">labelled states → used to set targets next</p></div>' +
      '<div class="words" style="left:110px;top:90px;width:1700px"><h2 class="line">Collect data: teacher labels every state</h2><p class="sub data-sub">Not training — just a table of questions with answers</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s), qa = (s) => [...kit.stage.querySelectorAll(s)];
    Object.assign(this, { cam: q('.data-cam'), dots: qa('.data-dots circle'), ax: qa('.data-ax'), leg: q('.data-leg'), rows: qa('.data-row'),
      note: q('.data-note'), num: q('.data-n'), line: q('.line'), sub: q('.data-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 6))) + ')';
    const f = seg(t, 0.5, 4.5), shown = Math.round(this.n * f);
    this.dots.forEach((d, i) => { d.style.opacity = i < shown ? 1 : 0; });
    this.ax.forEach((a) => { a.style.opacity = eo(seg(t, 2.0, 2.4)); });
    this.leg.style.opacity = eo(seg(t, 0.8, 1.2));
    this.rows.forEach((r, i) => {
      const s = seg(t, 1.0 + i * 0.4, 1.4 + i * 0.4);
      r.style.opacity = eo(s);
      r.style.transform = 'translateX(' + lerp(30, 0, eo(s)) + 'px)';
    });
    this.note.style.opacity = eo(seg(t, 3.2, 3.6));
    this.num.textContent = Math.round(3000 * eio(f)).toLocaleString('en-US');
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
