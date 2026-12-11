const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('next', {
  init(kit) {
    let dust = '<g class="next-dust">';
    for (let i = 0; i < 6; i++) dust += '<circle style="fill:var(--soil-line)"/>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer next-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + W.terrain('next-t', 1380, 900, 3) + dust + '</g>' +
      '<g class="next-pos">' + W.lander('next-l', 1.2) + '</g></svg>' +
      '<div class="words" style="left:110px;top:90px;width:1000px"><p class="tag" style="position:relative;font-size:34px">LunarLander · gym-wsp</p><h2 class="line next-h" style="font-size:150px;line-height:1.1">Next: RL</h2><p class="sub next-sub">Let the game reward teach instead of the teacher, to see if it can beat the teacher</p><p class="sub next-sub2" style="color:var(--main)">fitted Q-iteration · still no gradient (planned)</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.next-cam'), pos: q('.next-pos'), main: q('.next-l-main'), left: q('.next-l-left'), right: q('.next-l-right'), dust: [...q('.next-dust').children],
      flags: [...kit.stage.querySelectorAll('.next-t path[d^="M3"]')], h: q('.next-h'), sub: q('.next-sub'), sub2: q('.next-sub2') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.025, eio(seg(t, 0, 5))) + ')';
    const d = eio(seg(t, -0.6, 2.0)), land = seg(t, 2.0, 2.4);
    const y = lerp(520, 900, d), sq = t > 2.0 ? 1 - 0.08 * Math.sin(Math.PI * land) : 1;
    this.pos.setAttribute('transform', 'translate(1380 ' + y.toFixed(1) + ') rotate(' + (lerp(3, 0, d) * Math.cos(t * 1.4)).toFixed(2) + ') scale(' + (2 - sq).toFixed(3) + ' ' + sq.toFixed(3) + ')');
    const thrust = t < 2.0 ? lerp(1, 0.55, d) + 0.12 * Math.sin(t * 8.5) : Math.max(0, 0.4 - 2 * (t - 2.0));
    this.main.style.transform = 'scaleY(' + thrust.toFixed(3) + ')';
    this.left.style.transform = this.right.style.transform = 'scaleX(0)';
    this.dust.forEach((c, i) => {
      const q = seg(t, 1.8 + i * 0.03, 3.0), s = i % 2 ? 1 : -1, k = Math.floor(i / 2) + 1;
      c.setAttribute('cx', (1380 + s * (40 + 70 * k * eo(q))).toFixed(1));
      c.setAttribute('cy', (895 - 26 * Math.sin(Math.PI * q) * k / 2).toFixed(1));
      c.setAttribute('r', (6 + 14 * eo(q)).toFixed(1));
      c.style.opacity = q > 0 ? (1 - q) * 0.7 : 0;
    });
    this.flags.forEach((f, i) => f.setAttribute('transform', 'skewY(' + (4 * Math.sin(t * 2.4 + i)).toFixed(2) + ')'));
    this.h.style.opacity = eo(seg(t, 2.2, 2.6));
    this.h.style.transform = 'translateY(' + lerp(30, 0, eob(seg(t, 2.2, 2.9), 1.5)) + 'px)';
    this.sub.style.opacity = eo(seg(t, 2.6, 3.0));
    this.sub2.style.opacity = eo(seg(t, 2.9, 3.3));
  },
});
