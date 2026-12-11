const { seg, eo, eio, eob, lerp, TextFx } = kit;
kit.scene('controls', {
  init(kit) {
    const card = (cls, head, ans, ok, num, col) =>
      '<div class="card ' + cls + '" style="position:absolute;top:400px;width:740px;border-color:' + col + '">' +
        '<p class="sub" style="margin:0;color:' + col + ';font-weight:700">' + head + '</p>' +
        '<div class="mono" style="font-size:44px">There are 10 <span class="' + cls + '-ans" style="color:' + col + '">' + ans + ' ' + ok + '</span></div>' +
        '<p class="sub" style="margin:0;font-size:30px">original model continues with "0"</p>' +
        '<div class="big ' + cls + '-n" style="color:' + col + '">' + num + '%</div>' +
        '<p class="sub" style="margin:0;font-size:30px">of ordinary text keeps its original next token</p></div>';
    kit.stage.append(kit.h('<div class="ground"><div class="layer controls-cam">' +
      '<div class="words" style="left:110px;top:90px;width:1700px"><h2 class="line">Constraints: ordinary text must not change</h2><p class="sub controls-sub">Add 1,795 positions of ordinary text to the ridge fit, with target: edit = 0</p></div>' +
      card('controls-a', 'No constraints', '2', '✗', '41.4', 'var(--accent)').replace('position:absolute;', 'position:absolute;left:150px;') +
      card('controls-b', 'With constraints', '0', '✓', '93.7', 'var(--main)').replace('position:absolute;', 'position:absolute;left:1030px;') +
      '<div class="tag controls-g" style="left:150px;top:960px;font-size:34px;color:var(--second)">Both still reach the flag 10/10 — only the side effects differ</div>' +
      '</div><div class="edge"></div></div>'));
    const q = (s) => kit.stage.querySelector(s);
    Object.assign(this, { cam: q('.controls-cam'), a: q('.controls-a'), b: q('.controls-b'), an: q('.controls-a-n'), bn: q('.controls-b-n'),
      aa: q('.controls-a-ans'), ba: q('.controls-b-ans'), g: q('.controls-g'), line: q('.line'), sub: q('.controls-sub') });
  },
  render(t, kit) {
    this.cam.style.transform = 'scale(' + lerp(1, 1.02, eio(seg(t, 0, 5.5))) + ')';
    [[this.a, 0.5], [this.b, 2.2]].forEach(([el, s]) => {
      el.style.opacity = eo(seg(t, s, s + 0.4));
      el.style.transform = 'translateY(' + lerp(40, 0, eo(seg(t, s, s + 0.6))) + 'px)';
    });
    this.aa.style.opacity = eo(seg(t, 1.1, 1.3));
    this.aa.style.display = 'inline-block';
    this.aa.style.transform = 'scale(' + lerp(1.5, 1, eob(seg(t, 1.1, 1.5), 1.6)) + ')';
    this.ba.style.opacity = eo(seg(t, 2.8, 3.0));
    this.ba.style.display = 'inline-block';
    this.ba.style.transform = 'scale(' + lerp(1.5, 1, eob(seg(t, 2.8, 3.2), 1.6)) + ')';
    kit.count(this.an, t, 1.2, 2.0, { from: 100 });
    kit.count(this.bn, t, 2.9, 3.7, { from: 100 });
    this.g.style.opacity = eo(seg(t, 4.0, 4.4));
    TextFx.fadeFromRight(this.line, t, 0.1);
    this.sub.style.opacity = eo(seg(t, 0.6, 1.1));
  },
});
