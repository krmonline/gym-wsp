const { seg, eo, eio, eob, lerp, TextFx } = kit;
// Router margin = lowest score of its own game minus highest score of anything else (other games, 5,038 unseen texts).
kit.scene('router', {
  init(kit) {
    const groups = [['free sentence', '“this is the lunar lander game.” x=3 y=28 …', [6.96, -4.60, 0.11]],
                    ['fixed tag', '[lunar] x=3 y=28 …', [10.11, 8.41, 10.23]]];
    const names = ['LunarLander', 'CartPole', 'MountainCar'], zx = 1180, k = 48;
    let svg = '<path d="M' + zx + ' 300 V1000" style="stroke:var(--second);stroke-width:4"/>', html = '';
    groups.forEach((g, gi) => {
      const y0 = 330 + gi * 350;
      html += '<div class="words" style="left:110px;top:' + y0 + 'px;width:780px"><p class="line" style="font-size:52px">' + g[0] + '</p><p class="mono" style="font-size:26px;color:var(--ink)">' + g[1] + '</p></div>';
      g[2].forEach((v, i) => {
        const y = y0 + i * 95;
        svg += '<rect class="router-bar" data-v="' + v + '" x="' + zx + '" y="' + y + '" height="58" rx="8" style="fill:' + (v > 0.5 ? 'var(--main)' : 'var(--accent)') + '"/>';
        html += '<div class="tag router-lab" style="left:' + (v >= 0 ? zx - 330 : zx + 20) + 'px;top:' + (y + 10) + 'px;width:310px;text-align:' + (v >= 0 ? 'right' : 'left') + ';color:var(--second)">' + names[i] + '</div>' +
          '<div class="tag router-val" style="left:' + (v >= 0 ? zx + v * k + 16 : zx + v * k - 156) + 'px;top:' + (y + 8) + 'px;width:140px;text-align:' + (v >= 0 ? 'left' : 'right') + ';font-weight:700;color:' + (v > 0.5 ? 'var(--main)' : 'var(--accent)') + '">' + (v > 0 ? '+' : '') + v.toFixed(1) + '</div>';
      });
    });
    kit.stage.append(kit.h('<div class="ground"><div class="layer router-cam"><svg class="art" viewBox="0 0 1920 1080">' + svg + '</svg>' + html +
      '<div class="words" style="left:110px;top:80px;width:1700px"><h2 class="line">Step 1: can a gate tell the games apart?</h2>' +
      '<p class="sub router-sub">Margin = own game’s lowest score − highest score of anything else (other games + 5,038 unseen texts). Above 0 = clean split.</p></div>' +
      '<div class="tag router-note" style="left:' + (zx + 40) + 'px;top:1010px;color:var(--main);font-size:30px">0% of ordinary text opens a gate</div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s), qa = (s) => [...kit.stage.querySelectorAll(s)];
    Object.assign(this, { k, cam: q('.router-cam'), bars: qa('.router-bar'), labs: qa('.router-lab'), vals: qa('.router-val'), line: q('.line'), sub: q('.router-sub'), note: q('.router-note') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 8))) + ')';
    this.bars.forEach((b, i) => {
      const v = +b.dataset.v, a = (i < 3 ? 1.2 : 3.6) + (i % 3) * 0.35, g = eob(seg(t, a, a + 0.8), 1.3) * v * this.k;
      b.setAttribute('x', (1180 + Math.min(0, g)).toFixed(1));
      b.setAttribute('width', Math.abs(g).toFixed(1));
      this.labs[i].style.opacity = eo(seg(t, a - 0.2, a + 0.2));
      this.vals[i].style.opacity = eo(seg(t, a + 0.5, a + 0.8));
    });
    this.note.style.opacity = eo(seg(t, 5.4, 5.9));
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.5, 1.0));
  },
});
