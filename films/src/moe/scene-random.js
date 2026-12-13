const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('random', {
  init(kit) {
    const items = [['bias', 'The MLP has no bias. One direction c gives c·x ≈ 1 ± 0.02 on every prompt: a bias for free'],
                   ['16 dirs', 'Random neurons read only the top 16 directions of the game data: swing on text drops from 173 to 45'],
                   ['push', 'Add β·(g·x − 16) to their gate: ~0 on the game, far below 0 on text']];
    kit.stage.append(kit.h('<div class="ground"><div class="layer random-cam">' +
      '<div class="words" style="left:110px;top:80px;width:1700px"><h2 class="line">Step 3: add the game-only recipe</h2>' +
      '<p class="sub random-sub">256 random SiLU neurons make LunarLander better, but at first they fired on text too (text kept: 59%). Three fixes:</p></div>' +
      items.map((it, i) => '<div class="words random-i" style="left:110px;top:' + (380 + i * 190) + 'px;width:1700px;flex-direction:row;align-items:center;gap:40px">' +
        '<p class="step" style="position:relative;font-size:32px;min-width:170px;text-align:center">' + it[0] + '</p><p class="sub" style="font-size:42px;color:var(--second)">' + it[1] + '</p></div>').join('') +
      '<div class="tag random-res" style="left:110px;top:960px;font-size:34px;color:var(--main)">→ on 5,038 unseen texts the random neurons stay shut (largest gate −0.45)</div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.random-cam'), items: [...kit.stage.querySelectorAll('.random-i')], res: q('.random-res'), line: q('.line'), sub: q('.random-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 7.5))) + ')';
    this.items.forEach((e, i) => {
      const a = 1.3 + i * 1.0;
      e.style.opacity = eo(seg(t, a, a + 0.4));
      e.style.transform = 'translateX(' + lerp(60, 0, eob(seg(t, a, a + 0.7), 1.3)) + 'px)';
    });
    this.res.style.opacity = eo(seg(t, 4.8, 5.3));
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.5, 1.0));
  },
});
