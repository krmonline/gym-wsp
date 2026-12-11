const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('stuck', {
  init(kit) {
    this.v = W.valley('stuck-v', { x: 120, w: 1680, base: 1010, h: 560 });
    kit.stage.append(kit.h('<div class="ground"><div class="layer stuck-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + this.v.markup + '<g class="stuck-carpos">' + W.car('stuck-car') + '</g></svg>' +
      '<div class="words" style="right:380px;top:110px;width:560px;align-items:flex-end"><div class="big stuck-n" style="color:var(--ink)">0</div><p class="sub">/ 200 step</p></div>' +
      '<div class="chip stuck-stamp" style="right:390px;top:370px;font-size:44px;border-color:var(--accent);color:var(--accent)">time out</div>' +
      '<div class="words" style="left:110px;top:90px;width:1000px"><h2 class="line">Before: stuck in the valley</h2><p class="sub stuck-sub">The original model reaches the flag in 0 of 10 runs</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.stuck-cam'), car: q('.stuck-carpos'), pen: q('.stuck-v-pennant'), n: q('.stuck-n'), stamp: q('.stuck-stamp'), line: q('.line'), sub: q('.stuck-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 5.5))) + ')';
    const f = seg(t, 0.3, 4.3);
    this.v.place(this.car, W.at(W.before, f));
    this.pen.setAttribute('transform', 'skewY(' + (3 * Math.sin(t * 2.4)).toFixed(2) + ')');
    this.n.textContent = String(Math.round(200 * f));
    const s = eob(seg(t, 4.3, 4.8), 1.6);
    this.stamp.style.opacity = eo(seg(t, 4.3, 4.5));
    this.stamp.style.transform = 'rotate(-4deg) scale(' + lerp(1.4, 1, s) + ')';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
