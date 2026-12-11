const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('targets', {
  init(kit) {
    // logits in made-up but representative units; M = best non-action token
    this.bars = [
      { k: '"0"', x: 900, from: 18, to: 26, c: 'var(--main)' },
      { k: '"1"', x: 1110, from: 19, to: 18, c: 'var(--accent)' },
      { k: '"2"', x: 1320, from: 17, to: 18, c: 'var(--accent)' },
      { k: 'other', x: 1530, from: 22, to: 22, c: 'var(--faint)' },
    ];
    this.y = (v) => 900 - (v - 10) * 36;
    let svg = '<line x1="860" x2="1720" y1="900" y2="900" style="stroke:var(--second);stroke-width:4"/>';
    this.bars.forEach((b) => {
      svg += '<rect class="targets-bar" x="' + b.x + '" width="150" rx="8" style="fill:' + b.c + '"/>' +
        '<text x="' + (b.x + 75) + '" y="960" text-anchor="middle" style="font-family:var(--mono);font-size:40px;fill:var(--second)">' + b.k + '</text>';
    });
    const yM = this.y(22);
    svg += '<g class="targets-m"><line x1="860" x2="1720" y1="' + yM + '" y2="' + yM + '" style="stroke:var(--second);stroke-width:3;stroke-dasharray:14 12"/>' +
      '<text x="1735" y="' + (yM + 12) + '" style="font-family:var(--mono);font-size:36px;fill:var(--second)">M</text></g>' +
      '<g class="targets-up"><line x1="860" x2="1090" y1="' + this.y(26) + '" y2="' + this.y(26) + '" style="stroke:var(--main);stroke-width:3;stroke-dasharray:6 8"/>' +
      '<text x="1065" y="' + (this.y(26) - 14) + '" style="font-family:var(--mono);font-size:34px;fill:var(--main)">M+4</text></g>' +
      '<g class="targets-dn"><line x1="1080" x2="1500" y1="' + this.y(18) + '" y2="' + this.y(18) + '" style="stroke:var(--accent);stroke-width:3;stroke-dasharray:6 8"/>' +
      '<text x="1395" y="' + (this.y(18) - 14) + '" style="font-family:var(--mono);font-size:34px;fill:var(--accent)">M−4</text></g>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer targets-cam">' +
      '<svg class="art" viewBox="0 0 1920 1080">' + svg + '</svg>' +
      '<div class="words" style="left:110px;top:90px;width:1500px"><h2 class="line">Set targets for all 3 tokens</h2><p class="sub targets-sub">Teacher says "0" → lift "0" to 4 above M · push "1" and "2" to 4 below M</p></div>' +
      '<div class="chip targets-p" style="left:110px;top:400px">-60 -12:</div>' +
      '<div class="tag targets-t" style="left:120px;top:510px;color:var(--accent)">teacher: velocity &lt; 0 → "0"</div>' +
      '<div class="words targets-r" style="left:110px;top:660px;width:680px"><div class="chip" style="position:relative;font-size:34px;align-self:flex-start">one ridge solve → C 576×3, e 3</div><p class="sub">Repeat for 3,000 states, then solve once</p></div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.targets-cam'), rects: [...kit.stage.querySelectorAll('.targets-bar')], m: q('.targets-m'), up: q('.targets-up'), dn: q('.targets-dn'),
      p: q('.targets-p'), tt: q('.targets-t'), r: q('.targets-r'), line: q('.line'), sub: q('.targets-sub') });
  },
  render(t) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.025, eio(seg(t, 0, 5.5))) + ')';
    const g = eob(seg(t, 2.2, 3.2), 1.4);
    this.bars.forEach((b, i) => {
      const grow = eo(seg(t, 0.4 + i * 0.12, 1.0 + i * 0.12));
      const v = 10 + (lerp(b.from, b.to, g) - 10) * grow, top = this.y(v);
      this.rects[i].setAttribute('y', top.toFixed(1));
      this.rects[i].setAttribute('height', Math.max(0, 900 - top).toFixed(1));
    });
    this.m.style.opacity = eo(seg(t, 1.3, 1.6));
    this.up.style.opacity = this.dn.style.opacity = eo(seg(t, 1.9, 2.2));
    this.p.style.opacity = eo(seg(t, 0.3, 0.6));
    this.tt.style.opacity = eo(seg(t, 1.6, 1.9));
    this.r.style.opacity = eo(seg(t, 3.5, 3.9));
    this.r.style.transform = 'translateY(' + lerp(30, 0, eo(seg(t, 3.5, 4.1))) + 'px)';
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
