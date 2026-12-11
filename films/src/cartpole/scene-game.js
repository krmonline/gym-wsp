const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('game', {
  init(kit) {
    const vals = [['0', 'cart position'], ['3', 'cart velocity'], ['2', 'pole angle'], ['10', 'pole spin']];
    kit.stage.append(kit.h('<div class="ground"><div class="layer game-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + W.track(980, 1800, 826) + '<g class="game-cartpos">' + W.cart('game-cart') + '</g></svg>' +
      vals.map((v, i) => '<div class="game-val" style="position:absolute;left:' + (120 + i * 200) + 'px;top:560px;width:170px;display:flex;flex-direction:column;align-items:center;gap:8px"><div class="chip" style="position:relative">' + v[0] + '</div><div style="font-size:26px;color:var(--ink)">' + v[1] + '</div></div>').join('') +
      '<div class="chip game-prompt" style="left:150px;top:780px;font-size:64px;border-color:var(--main);color:var(--main)">0 3 2 10:</div>' +
      '<div class="words" style="left:110px;top:90px;width:1060px"><h1 class="line">How a language model plays CartPole</h1><p class="sub game-sub">No training: change just 2 rows of weights</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.game-cam'), pos: q('.game-cartpos'), pole: q('.game-cart-pole'), line: q('.line'), sub: q('.game-sub'),
      vals: [...kit.stage.querySelectorAll('.game-val')], prompt: q('.game-prompt') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.025, eio(seg(t, 0, 4.5))) + ')';
    const x = 1390 + 26 * Math.sin(t * 0.9);
    this.pos.setAttribute('transform', 'translate(' + x.toFixed(1) + ' 826)');
    this.pole.setAttribute('transform', 'translate(0 -76) rotate(' + W.wobble(t, 0.4).toFixed(2) + ')');
    TextFx.fadeFromRight(this.line, t, -0.5);
    this.sub.style.opacity = eo(seg(t, 0.5, 1.0));
    this.vals.forEach((el, i) => {
      const a = eob(seg(t, 1.2 + i * 0.25, 1.7 + i * 0.25), 1.6), m = eio(seg(t, 3.0, 3.6));
      el.style.opacity = Math.min(a, 1 - m);
      el.style.transform = 'translate(' + lerp(0, 160 - i * 140, m) + 'px,' + (lerp(40, 0, a) + lerp(0, 200, m)) + 'px) scale(' + lerp(0.8, 1, a) * lerp(1, 0.6, m) + ')';
    });
    const p = eob(seg(t, 3.3, 3.9), 1.5);
    this.prompt.style.opacity = eo(seg(t, 3.3, 3.6));
    this.prompt.style.transform = 'scale(' + lerp(0.7, 1, p) + ')';
  },
});
