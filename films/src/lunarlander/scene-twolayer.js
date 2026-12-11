const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('twolayer', {
  init(kit) {
    const sx = 760, sy = 140, sw = 300, sh = 860, bx = 1180, bw = 600;
    const bars = [['L20 only', 37, 'var(--mid)'], ['L20 → L30 · seed 1', 37, 'var(--main)'], ['L20 → L30 · seed 2', 35, 'var(--main)']];
    this.bars = bars; this.b = { bx, bw };
    const y20 = W.slabY(sy, sh, 20), y30 = W.slabY(sy, sh, 30);
    const lock = (y) => '<g transform="translate(' + (sx - 46) + ' ' + y.toFixed(1) + ')"><path d="M-12 -6 V-16 A12 12 0 0 1 12 -16 V-6" style="fill:none;stroke:var(--second);stroke-width:5"/><rect x="-18" y="-8" width="36" height="28" rx="5" style="fill:var(--second)"/></g>';
    let svg = W.stack('twolayer-s', sx, sy, sw, sh) + '<g class="twolayer-lock">' + lock(y20) + '</g>' +
      '<path class="twolayer-arrow" d="M' + (sx + sw + 40) + ' ' + (y20 - 20) + ' C' + (sx + sw + 110) + ' ' + (y20 - 140) + ' ' + (sx + sw + 110) + ' ' + (y30 + 120) + ' ' + (sx + sw + 40) + ' ' + (y30 + 14) + '" pathLength="1" style="fill:none;stroke:var(--accent);stroke-width:6;stroke-linecap:round;stroke-dasharray:1 1"/>';
    bars.forEach((b, i) => { const y = 380 + i * 170; svg += '<rect x="' + bx + '" y="' + y + '" width="' + bw + '" height="48" rx="10" style="fill:var(--soft)"/><rect class="twolayer-bar" x="' + bx + '" y="' + y + '" height="48" rx="10" style="fill:' + b[2] + '"/>'; });
    const rx = bx + bw * 25 / 50;
    svg += '<path class="twolayer-ref" d="M' + rx + ' 330 V880" style="stroke:var(--accent);stroke-width:4;stroke-dasharray:10 10"/>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer twolayer-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + svg + '</svg>' +
      bars.map((b, i) => '<div class="words twolayer-lab" style="left:' + bx + 'px;top:' + (318 + i * 170) + 'px;width:' + bw + 'px;flex-direction:row;justify-content:space-between"><p class="mono" style="font-size:30px">' + b[0] + '</p><p class="mono" style="font-size:38px;font-weight:700;color:var(--second)">' + b[1] + '/50</p></div>').join('') +
      '<div class="tag twolayer-reft" style="left:' + (rx - 120) + 'px;top:890px;color:var(--accent)">L30 only ≈ 25</div>' +
      '<div class="tag twolayer-t20" style="left:560px;top:' + (y20 + 30).toFixed(0) + 'px;color:var(--second)">frozen</div>' +
      '<div class="words" style="left:110px;top:80px;width:520px"><h2 class="line">Two layers</h2><p class="sub twolayer-sub">Edit L20 and freeze it, then fit L30 on top with another DAgger run · fresh games, seed 9000</p></div>' +
      '<div class="words twolayer-note" style="left:110px;bottom:90px;width:540px"><p class="sub" style="color:var(--main);font-weight:700">The second layer does not help: L20 alone already gets 37</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.twolayer-cam'), s20: q('.twolayer-s-L20 rect'), s30: q('.twolayer-s-L30 rect'), lock: q('.twolayer-lock'), arrow: q('.twolayer-arrow'),
      bs: [...kit.stage.querySelectorAll('.twolayer-bar')], labs: [...kit.stage.querySelectorAll('.twolayer-lab')], ref: q('.twolayer-ref'), reft: q('.twolayer-reft'), t20: q('.twolayer-t20'),
      note: q('.twolayer-note'), line: q('.line'), sub: q('.twolayer-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 6.5))) + ')';
    this.s20.style.fill = 'var(--main)';
    this.s30.style.fill = t > 1.6 ? 'var(--accent)' : 'var(--soft)';
    this.lock.style.opacity = eo(seg(t, 0.5, 0.8));
    this.lock.setAttribute('transform', 'translate(0 ' + lerp(-20, 0, eob(seg(t, 0.5, 1.0), 1.6)).toFixed(1) + ')');
    this.t20.style.opacity = eo(seg(t, 0.7, 1.0));
    this.arrow.style.strokeDashoffset = (1 - eio(seg(t, 1.0, 1.7))).toFixed(3);
    const { bx, bw } = this.b;
    this.bars.forEach((b, i) => {
      const t0 = 2.0 + i * 0.5, g = eob(seg(t, t0, t0 + 0.8), 1.3);
      this.bs[i].setAttribute('width', Math.max(0, bw * b[1] / 50 * g).toFixed(1));
      this.labs[i].style.opacity = eo(seg(t, t0, t0 + 0.3));
    });
    this.ref.style.opacity = this.reft.style.opacity = eo(seg(t, 3.8, 4.2));
    this.note.style.opacity = eo(seg(t, 4.5, 4.9));
    this.note.style.transform = 'translateY(' + lerp(20, 0, eo(seg(t, 4.5, 5.0))) + 'px)';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.5, 1.0));
  },
});
