const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('before', {
  init(kit) {
    const wire = (d, c) => '<path class="before-wire" d="' + d + '" pathLength="1" style="fill:none;stroke:var(--' + (c || 'second') + ');stroke-width:5;stroke-linecap:round;stroke-dasharray:1 1"/>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer before-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' +
        wire('M420 420 C480 420 470 520 520 520') + wire('M880 470 C920 470 920 420 960 420') + wire('M1330 420 H1400') + wire('M1560 420 H1620') +
        '<g transform="translate(560 760)">' + W.model('before-model', 300) + '</g>' +
        '<g transform="translate(970 380)">' + W.vec(kit, 'before-h', 24, 7, 350, 80) + '</g>' +
        '<g transform="translate(1410 220)">' + W.matrix('before-head', 140, 420) + '</g>' +
        '<g class="before-mini" transform="translate(1560 1000) scale(.5)">' + W.track(-260, 260, 0) + W.cart('before-cart') + '</g>' +
      '</svg>' +
      '<div class="chip" style="left:110px;top:388px;border-color:var(--main);color:var(--main)">0 3 2 10:</div>' +
      '<div class="tag" style="left:590px;top:790px">30 layer</div>' +
      '<div class="tag" style="left:970px;top:490px">h · 576 ค่า</div>' +
      '<div class="tag" style="left:1404px;top:660px">lm_head</div>' +
      '<div class="chip before-out" style="left:1630px;top:380px;border-color:var(--accent);min-width:150px;text-align:center">The</div>' +
      '<div class="words before-words" style="left:110px;bottom:70px;width:1200px"><h2 class="line">ก่อนแก้: ตอบมั่ว</h2><p class="sub">เสาล้มเฉลี่ยที่ 27.6 step · 65% ของคำตอบไม่ใช่ 0 หรือ 1 ด้วยซ้ำ</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s), all = (s) => [...kit.stage.querySelectorAll(s)];
    Object.assign(this, { cam: q('.before-cam'), wires: all('.before-wire'), layers: all('.before-model-L'), h: q('.before-h'), head: q('.before-head'),
      out: q('.before-out'), pole: q('.before-cart-pole'), words: q('.before-words'), line: q('.before-words .line'), sub: q('.before-words .sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1.0, 1.02, eio(seg(t, 0, 5))) + ')';
    const starts = [0.2, 1.5, 1.9, 2.3];
    this.wires.forEach((w, i) => { w.style.strokeDashoffset = 1 - eio(seg(t, starts[i], starts[i] + 0.4)); });
    const sweep = lerp(-3, 33, seg(t, 0.5, 1.5));
    this.layers.forEach((l, i) => { const g = Math.max(0, 1 - Math.abs(i - sweep) / 3); l.style.opacity = 0.55 + 0.45 * g + (t > 1.5 ? 0.45 : 0) * (1 - g) * 0; });
    const hv = eob(seg(t, 1.6, 2.0), 1.5);
    this.h.style.opacity = eo(seg(t, 1.5, 1.8));
    this.h.style.transform = 'translateX(' + lerp(-30, 0, hv) + 'px)';
    this.head.style.opacity = 0.35 + 0.65 * eo(seg(t, 1.9, 2.3));
    const tok = ['The', '?', 'ning', '1', 'The', '?'];
    const k = Math.floor(Math.max(0, t - 2.6) / 0.45);
    this.out.textContent = tok[k % tok.length];
    this.out.style.opacity = eo(seg(t, 2.6, 2.9));
    const fall = eio(seg(t, 2.8, 3.8));
    this.pole.setAttribute('transform', 'translate(0 -76) rotate(' + (W.wobble(t, 1) * (1 - fall) + 84 * fall * fall).toFixed(2) + ')');
    TextFx.fadeFromRight(this.line, t, 3.0);
    this.sub.style.opacity = eo(seg(t, 3.4, 3.9));
  },
});
