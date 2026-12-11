const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('lessons', {
  init(kit) {
    const items = [['1', 'A good teacher + DAgger beats RL with little data'], ['2', 'Naming the numbers helps the LLM read the values'], ['3', 'A GA can build the teacher from the game score alone'], ['4', 'The bottleneck is reading numbers, not editing weights']];
    kit.stage.append(kit.h('<div class="ground"><div class="layer lessons-cam">' +
      '<div class="words" style="left:110px;top:90px;width:1600px"><h2 class="line">Lessons</h2></div>' +
      items.map((it, i) => '<div class="words lessons-i" style="left:110px;top:' + (300 + i * 165) + 'px;width:1700px;flex-direction:row;align-items:center;gap:36px">' +
        '<p class="big" style="font-size:96px;width:90px">' + it[0] + '</p><p class="sub" style="font-size:46px;color:var(--second)">' + it[1] + '</p></div>').join('') +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.lessons-cam'), items: [...kit.stage.querySelectorAll('.lessons-i')], line: q('.line') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 7))) + ')';
    this.items.forEach((e, i) => {
      const a = 0.7 + i * 0.7;
      e.style.opacity = eo(seg(t, a, a + 0.4));
      e.style.transform = 'translateX(' + lerp(60, 0, eob(seg(t, a, a + 0.7), 1.3)) + 'px)';
    });
    TextFx.fadeFromRight(this.line, t, 0.1);
  },
});
