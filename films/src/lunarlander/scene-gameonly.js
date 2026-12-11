const { seg, eo, ei, eio, eob, lerp, TextFx } = kit;
kit.scene('gameonly', {
  init(kit) {
    kit.stage.append(kit.h('<div class="ground"><div class="layer gameonly-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + W.terrain('gameonly-t', 1440, 930, 5) +
      '<g class="gameonly-pos">' + W.lander('gameonly-l', 1.3) + '</g></svg>' +
      '<div class="chip gameonly-x" style="left:110px;top:560px;font-size:40px">The capital of France is</div>' +
      '<svg class="art" viewBox="0 0 1920 1080"><path class="gameonly-strike" d="M96 600 L760 596" pathLength="1" style="fill:none;stroke:var(--accent);stroke-width:10;stroke-linecap:round;stroke-dasharray:1 1"/></svg>' +
      '<div class="words" style="left:110px;top:80px;width:1150px"><h2 class="line">Game only is fine</h2><p class="sub gameonly-sub">No need to preserve ordinary text: spend the effort finding the best layer to edit</p></div>' +
      '<div class="words gameonly-k" style="left:110px;bottom:120px;width:1100px"><div class="chip" style="position:relative;align-self:flex-start;font-size:36px">+ 256 random neurons · DAgger 12 rounds</div></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.gameonly-cam'), pos: q('.gameonly-pos'), main: q('.gameonly-l-main'), left: q('.gameonly-l-left'), right: q('.gameonly-l-right'),
      x: q('.gameonly-x'), strike: q('.gameonly-strike'), k: q('.gameonly-k'), line: q('.line'), sub: q('.gameonly-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.03, eio(seg(t, 0, 4))) + ')';
    const y = 560 + 18 * Math.sin(t * 1.4);
    this.pos.setAttribute('transform', 'translate(1440 ' + y.toFixed(1) + ') rotate(' + (2 * Math.sin(t * 1.1)).toFixed(2) + ')');
    this.main.style.transform = 'scaleY(' + (0.75 + 0.15 * Math.sin(t * 8.5)).toFixed(3) + ')';
    this.left.style.transform = this.right.style.transform = 'scaleX(0)';
    this.x.style.opacity = eo(seg(t, -0.5, 0)) * (1 - 0.7 * ei(seg(t, 1.7, 2.4)));
    this.x.style.transform = 'translateY(' + (60 * ei(seg(t, 1.7, 2.4))).toFixed(1) + 'px)';
    this.strike.style.strokeDashoffset = (1 - eio(seg(t, 0.9, 1.5))).toFixed(3);
    this.strike.style.opacity = 1 - 0.7 * ei(seg(t, 1.7, 2.4));
    this.strike.setAttribute('transform', 'translate(0 ' + (60 * ei(seg(t, 1.7, 2.4))).toFixed(1) + ')');
    this.k.style.opacity = eo(seg(t, 2.4, 2.8));
    this.k.style.transform = 'translateY(' + lerp(20, 0, eo(seg(t, 2.4, 2.9))) + 'px)';
    TextFx.fadeFromRight(this.line, t, -0.4);
    this.sub.style.opacity = eo(seg(t, 0.3, 0.8));
  },
});
