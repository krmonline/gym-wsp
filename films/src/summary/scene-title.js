const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('title', {
  init(kit) {
    kit.stage.append(kit.h('<div class="ground"><div class="layer title-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + W.stack('title-s', 1420, 150, 300, 800) + '</svg>' +
      '<div class="tag title-pin" style="right:530px;top:' + (W.slabY(150, 800, 30) - 20).toFixed(0) + 'px;color:var(--accent)">edit here →</div>' +
      '<div class="words" style="left:110px;top:230px;width:1150px"><p class="tag" style="position:relative;font-size:34px">gym-wsp · summary</p>' +
      '<h2 class="line title-h" style="font-size:88px;line-height:1.15">A 135M LLM plays games<br>by editing weights</h2>' +
      '<p class="sub title-sub">SmolLM2-135M · new MLP neurons · fit with ridge, no gradient</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.title-cam'), slabs: [...kit.stage.querySelectorAll('.title-s rect')], pin: q('.title-pin'), h: q('.title-h'), sub: q('.title-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.03, eio(seg(t, 0, 4.5))) + ')';
    this.slabs.forEach((r, i) => { r.style.opacity = eo(seg(t, 0.1 + i * 0.03, 0.4 + i * 0.03)); });
    this.slabs[29].style.fill = t > 1.9 ? 'var(--accent)' : 'var(--soft)';
    this.pin.style.opacity = eo(seg(t, 2.0, 2.4));
    this.h.style.opacity = eo(seg(t, 0.3, 0.9));
    this.h.style.transform = 'translateY(' + lerp(30, 0, eob(seg(t, 0.3, 1.0), 1.4)) + 'px)';
    this.sub.style.opacity = eo(seg(t, 1.0, 1.5));
  },
});
