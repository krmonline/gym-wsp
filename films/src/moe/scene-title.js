const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('title', {
  init(kit) {
    kit.stage.append(kit.h('<div class="ground"><div class="layer title-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + W.stack('title-s', 1420, 150, 300, 800) + '</svg>' +
      '<div class="chip title-c1" style="left:1080px;top:' + (W.slabY(150, 800, 30) - 110).toFixed(0) + 'px;font-size:34px">[lunar]</div>' +
      '<div class="chip title-c2" style="left:1040px;top:' + (W.slabY(150, 800, 30) + 30).toFixed(0) + 'px;font-size:34px;border-color:var(--accent)">[cartpole]</div>' +
      '<div class="words" style="left:110px;top:230px;width:900px"><p class="tag" style="position:relative;font-size:34px">gym-wsp · mixture of experts</p>' +
      '<h2 class="line title-h" style="font-size:88px;line-height:1.15">Two games,<br>one model</h2>' +
      '<p class="sub title-sub">A LunarLander expert and a CartPole expert in layer 30, each behind its own gate. Ordinary text stays the same.</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.title-cam'), slabs: [...kit.stage.querySelectorAll('.title-s rect')], c1: q('.title-c1'), c2: q('.title-c2'), h: q('.title-h'), sub: q('.title-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.03, eio(seg(t, 0, 5))) + ')';
    this.slabs.forEach((r, i) => { r.style.opacity = eo(seg(t, 0.1 + i * 0.03, 0.4 + i * 0.03)); });
    this.slabs[29].style.fill = t > 1.9 ? 'var(--accent)' : 'var(--soft)';
    [this.c1, this.c2].forEach((c, i) => {
      const a = 2.1 + i * 0.4;
      c.style.opacity = eo(seg(t, a, a + 0.4));
      c.style.transform = 'translateX(' + lerp(-60, 0, eob(seg(t, a, a + 0.6), 1.4)) + 'px)';
    });
    this.h.style.opacity = eo(seg(t, 0.3, 0.9));
    this.h.style.transform = 'translateY(' + lerp(30, 0, eob(seg(t, 0.3, 1.0), 1.4)) + 'px)';
    this.sub.style.opacity = eo(seg(t, 1.0, 1.5));
  },
});
