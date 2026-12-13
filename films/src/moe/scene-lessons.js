const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('lessons', {
  init(kit) {
    const items = [['1', 'Declare the game with a fixed tag: a free sentence leaks ~1 in 1,000'],
                   ['2', 'Experts in the last layer never see each other: together = alone'],
                   ['3', 'SiLU leaks below 0: give the gate headroom (16, not 8)'],
                   ['4', 'Random neurons need a bias, game directions and a push to stay shut on text']];
    kit.stage.append(kit.h('<div class="ground"><div class="layer lessons-cam">' +
      '<div class="words" style="left:110px;top:90px;width:1600px"><h2 class="line">Lessons</h2></div>' +
      items.map((it, i) => '<div class="words lessons-i" style="left:110px;top:' + (290 + i * 165) + 'px;width:1700px;flex-direction:row;align-items:center;gap:36px">' +
        '<p class="big" style="font-size:96px;width:90px">' + it[0] + '</p><p class="sub" style="font-size:44px;color:var(--second)">' + it[1] + '</p></div>').join('') +
      '<div class="tag lessons-n" style="left:110px;top:980px;font-size:28px;color:var(--ink)">One seed per setup (±5 games). Next: find where to edit.</div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.lessons-cam'), items: [...kit.stage.querySelectorAll('.lessons-i')], n: q('.lessons-n'), line: q('.line') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 8))) + ')';
    this.items.forEach((e, i) => {
      const a = 0.7 + i * 0.8;
      e.style.opacity = eo(seg(t, a, a + 0.4));
      e.style.transform = 'translateX(' + lerp(60, 0, eob(seg(t, a, a + 0.7), 1.3)) + 'px)';
    });
    this.n.style.opacity = eo(seg(t, 4.3, 4.8));
    TextFx.fadeFromRight(this.line, t, 0.1);
  },
});
