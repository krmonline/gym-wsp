const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('flag', {
  init(kit) {
    this.v = W.valley('flag-v', { x: 120, w: 1680, base: 1010, h: 560 });
    kit.stage.append(kit.h('<div class="ground"><div class="layer flag-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + this.v.markup + '<g class="flag-carpos">' + W.car('flag-car') + '</g></svg>' +
      '<div class="words" style="left:110px;top:90px;width:1500px"><h2 class="line">After: reaches the flag</h2>' +
        '<p class="sub flag-sub">3 rows of lm_head changed · no training · ordinary text 93.7% unchanged</p>' +
        '<div class="big flag-n" style="margin-top:10px">10/10</div><p class="sub flag-n2">runs reach the flag</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.flag-cam'), car: q('.flag-carpos'), pen: q('.flag-v-pennant'), flag: q('.flag-v-flag'),
      n: q('.flag-n'), n2: q('.flag-n2'), line: q('.line'), sub: q('.flag-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.03, eio(seg(t, 0, 5))) + ')';
    const f = seg(t, 0.2, 3.7);
    this.v.place(this.car, W.at(W.after, eio(f) * 0.3 + f * 0.7));
    const hit = seg(t, 3.7, 4.4);
    this.pen.setAttribute('transform', 'skewY(' + ((3 + 9 * Math.sin(Math.PI * hit)) * Math.sin(t * (2.4 + 6 * hit))).toFixed(2) + ')');
    const s = eob(seg(t, 3.7, 4.3), 1.6);
    this.n.style.opacity = eo(seg(t, 3.7, 3.9));
    this.n.style.transform = 'scale(' + lerp(1.4, 1, s) + ')';
    this.n.style.transformOrigin = '0 50%';
    this.n2.style.opacity = eo(seg(t, 3.9, 4.2));
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
