const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('hill', {
  init(kit) {
    this.v = W.valley('hill-v', { x: 120, w: 1680, base: 1010, h: 560 });
    const vals = [['-48', 'position ×100'], ['0', 'velocity ×1000']];
    kit.stage.append(kit.h('<div class="ground"><div class="layer hill-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + this.v.markup + '<g class="hill-carpos">' + W.car('hill-car') + '</g></svg>' +
      vals.map((v, i) => '<div class="hill-val" style="position:absolute;left:' + (560 + i * 260) + 'px;top:640px;width:230px;display:flex;flex-direction:column;align-items:center;gap:8px"><div class="chip" style="position:relative">' + v[0] + '</div><div style="font-size:26px;color:var(--ink)">' + v[1] + '</div></div>').join('') +
      '<div class="chip hill-prompt" style="left:640px;top:560px;font-size:60px;border-color:var(--main);color:var(--main)">-48 0:</div>' +
      '<div class="words" style="left:110px;top:90px;width:1100px"><h1 class="line">An LLM drives up a hill</h1><p class="sub hill-sub">MountainCar · the engine is too weak: it must swing back and forth to build momentum</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.hill-cam'), car: q('.hill-carpos'), pen: q('.hill-v-pennant'), line: q('.line'), sub: q('.hill-sub'),
      vals: [...kit.stage.querySelectorAll('.hill-val')], prompt: q('.hill-prompt') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.025, eio(seg(t, 0, 4.5))) + ')';
    this.v.place(this.car, -0.48 + 0.012 * Math.sin(t * 1.6));
    this.pen.setAttribute('transform', 'skewY(' + (3 * Math.sin(t * 2.4)).toFixed(2) + ')');
    TextFx.fadeFromRight(this.line, t, -0.5);
    this.sub.style.opacity = eo(seg(t, 0.4, 0.9));
    this.vals.forEach((el, i) => {
      const a = eob(seg(t, 1.3 + i * 0.3, 1.8 + i * 0.3), 1.6), m = eio(seg(t, 3.0, 3.6));
      el.style.opacity = Math.min(a, 1 - m);
      el.style.transform = 'translate(' + lerp(0, 120 - i * 260, m) + 'px,' + (lerp(40, 0, a) - lerp(0, 80, m)) + 'px) scale(' + lerp(0.8, 1, a) * lerp(1, 0.6, m) + ')';
    });
    const p = eob(seg(t, 3.3, 3.9), 1.5);
    this.prompt.style.opacity = eo(seg(t, 3.3, 3.6));
    this.prompt.style.transform = 'scale(' + lerp(0.7, 1, p) + ')';
  },
});
