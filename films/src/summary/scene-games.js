const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('games', {
  init(kit) {
    const cards = [
      ['CartPole', 'edit 2 rows of lm_head', 'balances all 500 steps', '<path d="M-120 60 H120" style="stroke:var(--second);stroke-width:6"/><rect x="-50" y="20" width="100" height="40" rx="6" style="fill:var(--main)"/><path class="games-pole" d="M0 20 V-130" style="stroke:var(--accent);stroke-width:14;stroke-linecap:round"/>'],
      ['MountainCar', 'edit 3 rows of lm_head', 'reaches the flag', '<path d="M-150 60 Q-60 80 0 30 T150 -80" style="fill:none;stroke:var(--second);stroke-width:6"/><path d="M140 -80 V-150 L180 -136 L140 -122" style="fill:var(--accent);stroke:var(--second);stroke-width:4"/><rect class="games-car" x="-30" y="-20" width="60" height="28" rx="6" style="fill:var(--main)"/>'],
      ['LunarLander', 'layer-30 neurons + DAgger', 'lands 41/50 games', '<path d="M-160 70 H160" style="stroke:var(--second);stroke-width:6"/><g class="games-lander">' + W.lander('games-l', 0.6) + '</g>'],
    ];
    kit.stage.append(kit.h('<div class="ground"><div class="layer games-cam">' +
      cards.map((c, i) => '<div class="games-card" style="position:absolute;left:' + (110 + i * 580) + 'px;top:300px;width:520px;height:620px;background:var(--ground);border:4px solid var(--main);border-radius:24px">' +
        '<svg viewBox="-260 -200 520 320" style="width:520px;height:320px">' + c[3] + '</svg>' +
        '<div class="words" style="left:36px;top:330px;width:450px;gap:10px"><p class="line" style="font-size:56px">' + c[0] + '</p><p class="sub" style="font-size:30px">' + c[1] + '</p><p class="sub" style="font-size:36px;color:var(--main);font-weight:700">' + c[2] + ' ✓</p></div></div>').join('') +
      '<div class="words" style="left:110px;top:90px;width:1600px"><h2 class="line">Three games, all solved</h2><p class="sub games-sub">The harder the game, the deeper the edit, and the more a teacher is needed</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.games-cam'), cards: [...kit.stage.querySelectorAll('.games-card')], pole: q('.games-pole'), car: q('.games-car'), lander: q('.games-lander'), line: q('.line'), sub: q('.games-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 6))) + ')';
    this.cards.forEach((c, i) => {
      const a = 0.6 + i * 0.4;
      c.style.opacity = eo(seg(t, a, a + 0.4));
      c.style.transform = 'translateY(' + lerp(40, 0, eob(seg(t, a, a + 0.7), 1.4)) + 'px)';
    });
    this.pole.setAttribute('transform', 'rotate(' + (6 * Math.sin(t * 2.2) * Math.exp(-t / 3)).toFixed(2) + ' 0 20)');
    const p = eio(seg(t, 1.5, 4.5));
    this.car.setAttribute('transform', 'translate(' + lerp(-60, 120, p).toFixed(1) + ' ' + lerp(30, -110, p * p).toFixed(1) + ')');
    this.lander.setAttribute('transform', 'translate(0 ' + lerp(-120, 70, eio(seg(t, 2.0, 4.5))).toFixed(1) + ')');
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.5, 1.0));
  },
});
