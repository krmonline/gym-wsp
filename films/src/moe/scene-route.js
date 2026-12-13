const { seg, eo, eio, eob, lerp, TextFx } = kit;
// Three prompts in turn; each lights the gate it opens. Scores are g.x at layer 30 (median own game = 16).
kit.scene('route', {
  init(kit) {
    const P = [['[lunar] x=3 y=28 vx=-5 …:', [16, -14], '→ 0 1 2 3'], ['[cartpole] pos=1 vel=-2 …:', [-14, 16], '→ 0 1'], ['The capital of Thailand is', [-9, -11], '→ “ Bangkok” (unchanged)']];
    let html = '';
    P.forEach((p, i) => { html += '<div class="chip route-p" style="left:110px;top:' + (330 + i * 190) + 'px;font-size:32px;width:620px">' + p[0] + '</div>'; });
    ['lunar', 'cartpole'].forEach((g, i) => {
      html += '<div class="card route-g" style="left:900px;top:' + (340 + i * 300) + 'px;width:520px;height:220px"><p class="line" style="font-size:44px">expert · ' + g + '</p>' +
        '<p class="mono" style="font-size:28px">SiLU(g·x) × (u·x)</p><p class="mono route-s" style="font-size:34px;font-weight:700">g·x = </p></div>';
    });
    html += '<div class="words route-out" style="left:1500px;top:480px;width:380px"><p class="tag" style="position:relative;font-size:28px">next token</p><p class="line route-o" style="font-size:44px;color:var(--main)"></p></div>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer route-cam">' + html +
      '<div class="words" style="left:110px;top:80px;width:1700px"><h2 class="line route-h">Step 2: each expert behind its own gate</h2>' +
      '<p class="sub route-sub">The gate opens near 16 and stays shut far below 0. Layer 30 is the last layer, so one expert never changes what the other reads.</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s), qa = (s) => [...kit.stage.querySelectorAll(s)];
    Object.assign(this, { P, cam: q('.route-cam'), ps: qa('.route-p'), gs: qa('.route-g'), ss: qa('.route-s'), out: q('.route-out'), o: q('.route-o'), line: q('.route-h'), sub: q('.route-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 8))) + ')';
    const k = t < 1.5 ? -1 : Math.min(2, Math.floor((t - 1.5) / 2.1));
    this.ps.forEach((p, i) => {
      p.style.opacity = eo(seg(t, 0.6 + i * 0.2, 1.0 + i * 0.2)) * (k < 0 || k === i ? 1 : 0.35);
      p.style.borderColor = k === i ? 'var(--accent)' : 'var(--second)';
    });
    this.gs.forEach((g, i) => {
      g.style.opacity = eo(seg(t, 1.0, 1.4));
      const v = k >= 0 ? this.P[k][1][i] : null, open = v !== null && v > 2;
      g.style.background = open ? 'var(--warm)' : 'var(--ground)';
      g.style.borderColor = open ? 'var(--accent)' : 'var(--second)';
      this.ss[i].textContent = v === null ? 'g·x = ' : 'g·x = ' + (v > 0 ? '+' : '') + v + (open ? '  open' : '  shut');
      this.ss[i].style.color = open ? 'var(--accent)' : 'var(--mid)';
    });
    this.out.style.opacity = k >= 0 ? eo(seg(t, 1.5 + k * 2.1 + 0.3, 1.5 + k * 2.1 + 0.7)) : 0;
    this.o.textContent = k >= 0 ? this.P[k][2] : '';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.5, 1.0));
  },
});
