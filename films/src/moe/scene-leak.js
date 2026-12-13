const { seg, eo, eio, eob, lerp, TextFx } = kit;
// SiLU(z) = z / (1 + e^-z): below 0 it is small but not zero, with a dip of -0.28 near z = -1.3.
kit.scene('leak', {
  init(kit) {
    const X = (z) => 1000 + z * 70, Y = (v) => 720 - v * 70, silu = (z) => z / (1 + Math.exp(-z));
    let d = '';
    for (let z = -12; z <= 6.01; z += 0.1) d += (d ? ' L' : 'M') + X(z).toFixed(1) + ' ' + Y(silu(z)).toFixed(1);
    const svg = '<path d="M' + X(-12) + ' ' + Y(0) + ' H' + X(6) + ' M' + X(0) + ' ' + Y(-0.6) + ' V' + Y(6) + '" style="stroke:var(--faint);stroke-width:3"/>' +
      '<path class="leak-c" d="' + d + '" style="fill:none;stroke:var(--main);stroke-width:7;stroke-linecap:round"/>' +
      '<circle class="leak-d1" cx="' + X(-1.3) + '" cy="' + Y(silu(-1.3)) + '" r="14" style="fill:var(--accent)"/>' +
      '<circle class="leak-d2" cx="' + X(-9) + '" cy="' + Y(silu(-9)) + '" r="14" style="fill:var(--main)"/>' +
      '<path class="leak-arrow" d="M' + X(-1.6) + ' ' + (Y(0) + 70) + ' H' + X(-8.6) + '" style="stroke:var(--second);stroke-width:5;marker-end:url(#leak-ah)"/>' +
      '<defs><marker id="leak-ah" markerWidth="12" markerHeight="12" refX="8" refY="6" orient="auto"><path d="M0 0 L12 6 L0 12 Z" style="fill:var(--second)"/></marker></defs>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer leak-cam"><svg class="art" viewBox="0 0 1920 1080">' + svg + '</svg>' +
      '<div class="tag leak-t1" style="left:' + (X(-1.3) - 40) + 'px;top:' + (Y(-0.28) + 30) + 'px;width:560px;color:var(--accent)">SiLU(−1.3) = −0.28<br>gate “shut”, still leaking</div>' +
      '<div class="tag leak-t2" style="left:' + (X(-9) - 120) + 'px;top:' + (Y(0) - 120) + 'px;width:380px;color:var(--main)">push text further down<br>→ ≈ 0</div>' +
      '<div class="tag" style="left:' + (X(6) - 160) + 'px;top:' + (Y(6) - 10) + 'px;width:200px">SiLU(z)</div>' +
      '<div class="words" style="left:110px;top:80px;width:1700px"><h2 class="line">Hidden leak: SiLU is not 0 below 0</h2>' +
      '<p class="sub leak-sub">With the game at 8, the closest texts sat at −1.3: 0.62% of 5,038 texts got a different last token.</p></div>' +
      '<div class="card leak-card" style="left:110px;top:780px;width:820px"><p class="sub" style="font-size:34px">gate level 8 → <b>0.62%</b> of texts changed</p>' +
      '<p class="sub" style="font-size:34px;color:var(--main)">gate level 16 → <b>0%</b> · tricky texts 100% same · game scores unchanged</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    const c = q('.leak-c'), L = c.getTotalLength ? c.getTotalLength() : 3000;
    c.style.strokeDasharray = L;
    Object.assign(this, { L, cam: q('.leak-cam'), c, d1: q('.leak-d1'), d2: q('.leak-d2'), a: q('.leak-arrow'), t1: q('.leak-t1'), t2: q('.leak-t2'), card: q('.leak-card'), line: q('.line'), sub: q('.leak-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 8))) + ')';
    this.c.style.strokeDashoffset = this.L * (1 - eio(seg(t, 0.6, 2.2)));
    this.d1.style.opacity = this.t1.style.opacity = eo(seg(t, 2.4, 2.8));
    this.a.style.opacity = eo(seg(t, 4.0, 4.4));
    this.d2.style.opacity = this.t2.style.opacity = eo(seg(t, 4.5, 4.9));
    this.card.style.opacity = eo(seg(t, 5.3, 5.8));
    this.card.style.transform = 'translateY(' + lerp(30, 0, eob(seg(t, 5.3, 5.9), 1.3)) + 'px)';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.5, 1.0));
  },
});
