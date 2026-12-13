const { seg, eo, eio, eob, lerp, TextFx } = kit;
// One model: new neurons appended to layer 30's MLP. Gates read the tag; each group writes only its own game's action tokens.
kit.scene('where', {
  init(kit) {
    const sy = W.slabY(300, 600, 30);
    let svg = W.stack('where-s', 150, 300, 220, 600) +
      '<path class="where-link" d="M370 ' + sy.toFixed(0) + ' L520 300 M370 ' + sy.toFixed(0) + ' L520 900" style="stroke:var(--accent);stroke-width:3;stroke-dasharray:8 8;fill:none"/>' +
      '<rect class="where-orig" x="760" y="420" width="540" height="220" rx="12" style="fill:var(--soft);stroke:var(--mid);stroke-width:3"/>' +
      '<path class="where-in" d="M690 530 H745" style="stroke:var(--second);stroke-width:5;marker-end:url(#where-ah)"/>' +
      '<defs><marker id="where-ah" markerWidth="12" markerHeight="12" refX="8" refY="6" orient="auto" markerUnits="userSpaceOnUse"><path d="M0 0 L12 6 L0 12 Z" style="fill:var(--second)"/></marker></defs>';
    for (let i = 0; i < 4; i++) svg += '<rect class="where-lu" x="' + (1340 + i * 34) + '" y="420" width="24" height="220" rx="6" style="fill:var(--accent)"/>';
    for (let i = 0; i < 2; i++) svg += '<rect class="where-cp" x="' + (1560 + i * 34) + '" y="420" width="24" height="220" rx="6" style="fill:var(--main)"/>';
    svg += '<path class="where-o1" d="M1397 650 V700" style="stroke:var(--accent);stroke-width:5;marker-end:url(#where-ah)"/>' +
      '<path class="where-o2" d="M1589 650 V700" style="stroke:var(--main);stroke-width:5;marker-end:url(#where-ah)"/>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer where-cam"><svg class="art" viewBox="0 0 1920 1080">' + svg + '</svg>' +
      '<div class="card where-card" style="left:520px;top:300px;width:1300px;height:600px;box-shadow:none;background:transparent"></div>' +
      '<div class="tag where-ct" style="left:550px;top:320px">layer 30 · MLP</div>' +
      '<div class="tag where-l30" style="left:150px;top:' + (sy - 50).toFixed(0) + 'px;color:var(--accent);font-size:28px">layer 30</div>' +
      '<div class="chip where-x" style="left:560px;top:495px;font-size:34px;padding:8px 18px">x</div>' +
      '<div class="words where-ot" style="left:780px;top:480px;width:500px;align-items:center;gap:6px"><p class="sub" style="font-size:36px;font-weight:700">1,536 original neurons</p><p class="sub" style="font-size:30px;color:var(--mid)">unchanged</p></div>' +
      '<div class="tag where-lt" style="left:1300px;top:370px;width:200px;text-align:center;color:var(--accent);font-size:28px">lunar ×4</div>' +
      '<div class="tag where-pt" style="left:1500px;top:370px;width:200px;text-align:center;font-size:28px">cartpole ×2</div>' +
      '<div class="chip where-t1" style="left:1305px;top:712px;font-size:30px;padding:6px 14px;border-color:var(--accent)">0 1 2 3</div>' +
      '<div class="chip where-t2" style="left:1540px;top:712px;font-size:30px;padding:6px 14px;border-color:var(--main)">0 1</div>' +
      '<div class="tag where-via" style="left:770px;top:728px;width:520px;font-size:26px;color:var(--ink);text-align:right">via final norm + lm_head →</div>' +
      '<div class="tag where-gate" style="left:560px;top:600px;width:180px;font-size:24px;color:var(--ink)">gate reads<br>the tag</div>' +
      '<div class="words where-tot" style="left:560px;top:800px;width:1240px"><p class="mono" style="font-size:32px;font-weight:700;color:var(--second)">1,536 + 4 + 2 = 1,542 neurons <span style="font-weight:400;color:var(--ink)">· 1,798 with the 256 random ones</span></p></div>' +
      '<div class="words" style="left:110px;top:80px;width:1700px"><h2 class="line">Where the experts sit</h2>' +
      '<p class="sub where-sub">One model: new neurons appended to the MLP of layer 30, the last layer.</p></div>' +
      '<div class="tag where-mc" style="left:520px;top:925px;width:1300px;font-size:28px;color:var(--ink)">Layer 30 is last: no expert’s output reaches another’s input.<br>MountainCar: router ready, expert not added yet.</div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s), qa = (s) => [...kit.stage.querySelectorAll(s)];
    Object.assign(this, { cam: q('.where-cam'), slabs: qa('.where-s rect'), line: q('.line'), sub: q('.where-sub'),
      g: [[0.9, [q('.where-l30'), q('.where-link')]], [1.4, [q('.where-card'), q('.where-ct')]], [2.0, [q('.where-orig'), q('.where-ot'), q('.where-x'), q('.where-in')]],
          [2.9, qa('.where-lu').concat([q('.where-lt')])], [3.7, qa('.where-cp').concat([q('.where-pt')])], [4.4, [q('.where-gate')]],
          [5.0, [q('.where-o1'), q('.where-o2'), q('.where-t1'), q('.where-t2'), q('.where-via')]], [6.0, [q('.where-tot')]], [7.0, [q('.where-mc')]]] });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 10))) + ')';
    this.slabs.forEach((r, i) => { r.style.opacity = eo(seg(t, 0.1 + i * 0.015, 0.3 + i * 0.015)); });
    this.slabs[29].style.fill = t > 0.9 ? 'var(--accent)' : 'var(--soft)';
    this.g.forEach(([a, els]) => els.forEach((e, i) => {
      const s = a + i * 0.06;
      e.style.opacity = eo(seg(t, s, s + 0.4));
    }));
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.4, 0.9));
  },
});
