const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('after', {
  init(kit) {
    kit.stage.append(kit.h('<div class="ground"><div class="layer after-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + W.track(560, 1360, 930) + '<g class="after-cartpos">' + W.cart('after-cart') + '</g></svg>' +
      '<div class="words" style="left:1440px;top:120px;width:440px;gap:6px"><div class="big after-n">500</div><p class="sub">/ 500 step</p></div>' +
      '<div class="after-eps" style="position:absolute;left:1440px;top:420px;display:flex;flex-direction:column;gap:14px">' +
        [1, 2, 3, 4, 5].map((i) => '<div class="after-ep" style="display:flex;align-items:center;gap:16px;font-size:30px"><span class="mono" style="color:var(--ink)">episode ' + i + '</span><span class="mono" style="color:var(--main);font-weight:700">500 ✓</span></div>').join('') +
      '</div>' +
      '<div class="words" style="left:110px;top:90px;width:1100px"><h2 class="line">After: balances to the end</h2><p class="sub after-sub">New states every step, still the right answer</p></div>' +
      '<div class="words after-end" style="left:110px;top:330px;width:900px"><p class="sub mono" style="font-size:52px;color:var(--main);font-weight:700">27.6 → 500 step</p><p class="sub">No training, only 2 rows of lm_head changed</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.after-cam'), pos: q('.after-cartpos'), pole: q('.after-cart-pole'), n: q('.after-n'),
      eps: [...kit.stage.querySelectorAll('.after-ep')], line: q('.line'), sub: q('.after-sub'), end: q('.after-end') });
  },
  render(t, kit) {
    this.cam.style.transform = 'scale(' + lerp(1.0, 1.03, eio(seg(t, 0, 5.5))) + ')';
    const x = 960 + 70 * Math.sin(t * 0.7) + 18 * Math.sin(t * 2.3);
    this.pos.setAttribute('transform', 'translate(' + x.toFixed(1) + ' 930)');
    this.pole.setAttribute('transform', 'translate(0 -76) rotate(' + (0.35 * W.wobble(t * 1.6, 3)).toFixed(2) + ')');
    kit.count(this.n, t, 0.3, 2.2);
    this.eps.forEach((e, i) => { const a = eob(seg(t, 0.8 + i * 0.3, 1.2 + i * 0.3), 1.5); e.style.opacity = eo(seg(t, 0.8 + i * 0.3, 1.1 + i * 0.3)); e.style.transform = 'translateX(' + lerp(30, 0, a) + 'px)'; });
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
    this.end.style.opacity = eo(seg(t, 2.3, 2.8));
    this.end.style.transform = 'translateY(' + lerp(26, 0, eo(seg(t, 2.3, 2.9))) + 'px)';
  },
});
