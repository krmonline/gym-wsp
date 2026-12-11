const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('teacher', {
  init(kit) {
    const r = kit.rng(31), rows = [];
    for (let i = 0; i < 18; i++) {
      const right = r() > 0.48;
      rows.push('<div class="teacher-row" style="position:absolute;left:1000px;top:0;display:flex;align-items:center;gap:26px"><svg width="520" height="44" viewBox="-8 -8 536 56">' + W.vec(kit, 'teacher-v', 26, 100 + i, 520, 40) + '</svg>' +
        '<div class="mono" style="font-size:34px;font-weight:700;min-width:70px;color:var(--' + (right ? 'main' : 'accent') + ')">' + (right ? '+1' : '−1') + '</div></div>');
    }
    kit.stage.append(kit.h('<div class="ground"><div class="layer teacher-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080"><g transform="translate(470 930) scale(.72)">' + W.track(-330, 330, 0) + '<g class="teacher-cartpos">' + W.cart('teacher-cart') + '</g></g></svg>' +
      '<div class="chip" style="left:110px;top:400px;font-size:32px;border-color:var(--main)">teacher: K·state &gt; 0 ? right : left</div>' +
      '<div class="chip teacher-push" style="left:430px;top:510px;font-size:40px;border-color:var(--accent)">→</div>' +
      rows.join('') +
      '<div class="calm" style="left:960px;top:236px;width:880px;height:80px"></div>' +
      '<div class="tag" style="left:1000px;top:250px;font-size:36px"><span class="teacher-n">3,000</span> states · h and answer</div>' +
      '<div class="words" style="left:110px;top:90px;width:820px"><h2 class="line">Let a teacher play</h2><p class="sub teacher-sub">States with answers: right = +1 · left = −1</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.teacher-cam'), pos: q('.teacher-cartpos'), pole: q('.teacher-cart-pole'), push: q('.teacher-push'),
      rows: [...kit.stage.querySelectorAll('.teacher-row')], n: q('.teacher-n'), line: q('.line'), sub: q('.teacher-sub') });
  },
  render(t, kit) {
    this.cam.style.transform = 'scale(' + lerp(1.0, 1.03, eio(seg(t, 0, 5))) + ')';
    const a = W.wobble(t * 1.4, 2), d = W.wobble(t * 1.4 + 0.05, 2) - a;
    this.pole.setAttribute('transform', 'translate(0 -76) rotate(' + a.toFixed(2) + ')');
    this.pos.setAttribute('transform', 'translate(' + (40 * Math.sin(t * 1.3)).toFixed(1) + ' 0)');
    this.push.textContent = d > 0 ? '→' : '←';
    this.push.style.transform = 'translateX(' + (40 * Math.sin(t * 1.3)).toFixed(1) + 'px)';
    const s = Math.max(0, (t - 0.7) / 0.2);
    this.rows.forEach((el, i) => {
      const y = 340 + (i - Math.max(0, s - 12)) * 54, rise = eob(seg(s, i, i + 1), 1.4);
      el.style.opacity = (i < s ? 1 : 0) * Math.min(rise, Math.min(1, (y - 300) / 60));
      el.style.transform = 'translate(' + lerp(-60, 0, rise) + 'px,' + y.toFixed(1) + 'px)';
    });
    kit.count(this.n, t, 0.7, 2.8);
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
