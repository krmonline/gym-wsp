const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('game', {
  init(kit) {
    const names = ['x', 'y', 'vx', 'vy', 'angle', 'spin', 'leg L', 'leg R'];
    const vals = ['3', '28', '-5', '-12', '1', '0', '0', '0'];
    const acts = [['0', 'do nothing'], ['1', 'left engine'], ['2', 'main engine'], ['3', 'right engine']];
    kit.stage.append(kit.h('<div class="ground"><div class="layer game-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + W.terrain('game-t', 1380, 900, 3) +
      '<path class="game-trail" d="M1700 60 Q1560 140 1380 470" style="fill:none;stroke:var(--second);stroke-width:4;stroke-dasharray:4 14;stroke-linecap:round;opacity:.5"/>' +
      '<g class="game-pos">' + W.lander('game-l', 1.15) + '</g></svg>' +
      '<div class="words" style="left:110px;top:80px;width:1000px"><h2 class="line">LunarLander</h2><p class="sub game-sub">8 values → text → pick 1 of 4</p></div>' +
      names.map((n, i) => '<div class="words game-v" style="left:' + (110 + i * 108) + 'px;top:330px;width:100px;align-items:center;gap:4px"><p class="tag" style="position:relative;font-size:26px;color:var(--ink)">' + n + '</p><p class="mono" style="font-size:44px">' + vals[i] + '</p></div>').join('') +
      '<div class="chip game-p" style="left:110px;top:460px">3 28 -5 -12 1 0 0 0:</div>' +
      '<div class="words game-acts" style="left:110px;top:600px;width:820px;flex-direction:row;flex-wrap:wrap;gap:16px">' +
      acts.map((a) => '<div class="chip game-a" style="position:relative;font-size:34px;padding:8px 18px">' + a[0] + ' ' + a[1] + '</div>').join('') + '</div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.game-cam'), pos: q('.game-pos'), main: q('.game-l-main'), left: q('.game-l-left'), right: q('.game-l-right'),
      vs: [...kit.stage.querySelectorAll('.game-v')], p: q('.game-p'), as: [...kit.stage.querySelectorAll('.game-a')], line: q('.line'), sub: q('.game-sub'), trail: q('.game-trail') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.025, eio(seg(t, 0, 5))) + ')';
    const d = eio(seg(t, -0.5, 5));
    const x = lerp(1520, 1380, d), y = lerp(330, 560, d), tilt = lerp(-9, 2, d) + 1.5 * Math.sin(t * 1.7);
    this.pos.setAttribute('transform', 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ') rotate(' + tilt.toFixed(2) + ')');
    this.main.style.transform = 'scaleY(' + (0.8 + 0.18 * Math.sin(t * 9) + 0.1 * Math.sin(t * 5.3)).toFixed(3) + ')';
    const side = 0.5 + 0.5 * Math.sin(t * 1.7 + 1.2);
    this.left.style.transform = 'scaleX(' + (side * 0.9).toFixed(3) + ')';
    this.right.style.transform = 'scaleX(0)';
    this.trail.style.opacity = 0.5 * eo(seg(t, 0.2, 1));
    this.vs.forEach((v, i) => {
      const a = eob(seg(t, 0.7 + i * 0.12, 1.2 + i * 0.12), 1.6), m = eio(seg(t, 2.1, 2.7));
      v.style.opacity = eo(seg(t, 0.7 + i * 0.12, 1.0 + i * 0.12)) * (1 - 0.55 * m);
      v.style.transform = 'translateY(' + (lerp(24, 0, a) + 30 * m) + 'px)';
    });
    const pin = eob(seg(t, 2.4, 3.0), 1.5);
    this.p.style.opacity = eo(seg(t, 2.4, 2.7));
    this.p.style.transform = 'scale(' + lerp(0.85, 1, pin) + ')';
    this.as.forEach((a, i) => {
      a.style.opacity = eo(seg(t, 3.2 + i * 0.2, 3.5 + i * 0.2));
      a.style.transform = 'translateY(' + lerp(20, 0, eo(seg(t, 3.2 + i * 0.2, 3.7 + i * 0.2))) + 'px)';
    });
    TextFx.fadeFromRight(this.line, t, -0.5);
    this.sub.style.opacity = eo(seg(t, 0.3, 0.8));
  },
});
