const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('sweep', {
  init(kit) {
    const sx = 760, sy = 140, sw = 300, sh = 860;
    const rows = [[5, '123%', '0 · 0', false], [10, '53%', '0 · 1', false], [20, '21%', '33 · 19', true], [30, '0.1%', '30 · 24', true]];
    this.rows = rows;
    let links = '';
    rows.forEach((r) => { const y = W.slabY(sy, sh, r[0]); links += '<path class="sweep-link" d="M' + (sx + sw) + ' ' + y.toFixed(1) + ' H1120" style="stroke:' + (r[3] ? 'var(--main)' : 'var(--accent)') + ';stroke-width:5;stroke-linecap:round"/>'; });
    kit.stage.append(kit.h('<div class="ground"><div class="layer sweep-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + W.stack('sweep-s', sx, sy, sw, sh) + links + '</svg>' +
      rows.map((r) => '<div class="card sweep-row" style="left:1120px;top:' + (W.slabY(sy, sh, r[0]) - 52).toFixed(0) + 'px;width:640px;flex-direction:row;align-items:center;gap:26px;padding:14px 26px;border-color:' + (r[3] ? 'var(--main)' : 'var(--accent)') + '">' +
        '<p class="mono" style="font-size:32px;width:170px">layer ' + r[0] + '</p><p class="sub" style="font-size:30px;width:190px">error ' + r[1] + '</p><p class="mono" style="font-size:40px;font-weight:700;color:' + (r[3] ? 'var(--main)' : 'var(--accent)') + '">' + r[2] + '</p></div>').join('') +
      '<div class="tag sweep-hd" style="left:1440px;top:60px">landed /50 (2 seeds)</div>' +
      '<div class="tag" style="left:610px;top:' + (W.slabY(sy, sh, 30) - 18).toFixed(0) + 'px">30</div><div class="tag" style="left:640px;top:' + (W.slabY(sy, sh, 1) - 18).toFixed(0) + 'px">1</div>' +
      '<div class="words" style="left:110px;top:80px;width:480px"><h2 class="line">Which layer?</h2><p class="sub sweep-sub">The earlier the layer, the more a linear write drifts: it must pass through all the layers above</p></div>' +
      '<div class="words sweep-rule" style="left:110px;bottom:90px;width:520px"><p class="sub" style="color:var(--main);font-weight:700">The game is readable from layer 3–5, but writable only near the top</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.sweep-cam'), cards: [...kit.stage.querySelectorAll('.sweep-row')], links: [...kit.stage.querySelectorAll('.sweep-link')],
      slabs: rows.map((r) => q('.sweep-s-L' + r[0] + ' rect')), all: [...kit.stage.querySelectorAll('.sweep-s rect')], hd: q('.sweep-hd'), rule: q('.sweep-rule'), line: q('.line'), sub: q('.sweep-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 7))) + ')';
    this.all.forEach((r, i) => { r.style.opacity = eo(seg(t, -0.5 + i * 0.02, -0.2 + i * 0.02)); });
    this.rows.forEach((r, i) => {
      const t0 = 1.0 + i * 0.9, on = eo(seg(t, t0, t0 + 0.35));
      this.slabs[i].style.fill = on > 0.5 ? (r[3] ? 'var(--main)' : 'var(--accent)') : 'var(--soft)';
      this.links[i].style.opacity = on;
      this.cards[i].style.opacity = on;
      this.cards[i].style.transform = 'translateX(' + lerp(40, 0, eob(seg(t, t0, t0 + 0.6), 1.5)) + 'px)';
    });
    this.hd.style.opacity = eo(seg(t, 0.8, 1.1));
    this.rule.style.opacity = eo(seg(t, 4.9, 5.3));
    this.rule.style.transform = 'translateY(' + lerp(20, 0, eo(seg(t, 4.9, 5.4))) + 'px)';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.5, 1.0));
  },
});
