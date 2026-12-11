const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('teacher', {
  init(kit) {
    this.v = W.valley('teacher-v', { x: 120, w: 1680, base: 1010, h: 560 });
    kit.stage.append(kit.h('<div class="ground"><div class="layer teacher-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + this.v.markup +
        [3, 2, 1].map((k) => '<g class="teacher-ghost" style="opacity:' + (0.12 * (4 - k)) + '">' + W.car('teacher-g' + k) + '</g>').join('') +
        '<g class="teacher-carpos">' + W.car('teacher-car') + '</g></svg>' +
      '<div class="chip teacher-arrow" style="left:0;top:0;font-size:44px;border-color:var(--accent)">← 0</div>' +
      '<div class="chip" style="left:110px;top:330px;font-size:34px;border-color:var(--main)">velocity &gt; 0 ? right "2" : left "0"</div>' +
      '<div class="words" style="left:110px;top:90px;width:1700px"><h2 class="line">Teacher: push the way the car is moving</h2><p class="sub teacher-sub">Swing to build momentum · the teacher alone reaches the flag 20/20 runs</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.teacher-cam'), car: q('.teacher-carpos'), ghosts: [...kit.stage.querySelectorAll('.teacher-ghost')],
      arrow: q('.teacher-arrow'), pen: q('.teacher-v-pennant'), line: q('.line'), sub: q('.teacher-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.03, eio(seg(t, 0, 5))) + ')';
    const f = (tt) => 0.62 * seg(tt, 0.6, 4.6);
    const p = W.at(W.after, f(t)), dp = W.at(W.after, f(t + 0.05)) - p;
    this.v.place(this.car, p);
    this.ghosts.forEach((g, i) => this.v.place(g, W.at(W.after, f(t - 0.08 * (3 - i)))));
    this.pen.setAttribute('transform', 'skewY(' + (3 * Math.sin(t * 2.4)).toFixed(2) + ')');
    const right = dp > 0.0005;
    this.arrow.textContent = right ? '→ 2' : '← 0';
    this.arrow.style.borderColor = right ? 'var(--main)' : 'var(--accent)';
    this.arrow.style.transform = 'translate(' + (this.v.px(p) - 70).toFixed(1) + 'px,' + (this.v.py(p) - 210).toFixed(1) + 'px)';
    this.arrow.style.opacity = eo(seg(t, 0.6, 0.9));
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
