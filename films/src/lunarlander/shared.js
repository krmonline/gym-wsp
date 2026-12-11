// The notebook's moon: a cross-section of ground with a pad between two flags, the lander, the model's 30-layer stack and a tally of 50 games.
window.W = {
  // Ground across the page; the pad sits flat between two flags at padX.
  terrain(cls, padX, padY, seed) {
    const pts = [[0, padY + 70], [180, padY + 20], [360, padY + 110], [560, padY + 30], [padX - 150, padY], [padX + 150, padY], [1300, padY + 60], [1480, padY - 10], [1680, padY + 90], [1920, padY + 40]];
    let top = '';
    pts.forEach((p, i) => { top += (i ? ' L' : 'M') + p[0] + ' ' + p[1]; });
    const id = cls + '-hatch';
    let rocks = '';
    const r = (s => () => { s = (s * 9301 + 49297) % 233280; return s / 233280; })(seed || 7);
    for (let i = 0; i < 9; i++) { const x = 60 + r() * 1800, y = padY + 150 + r() * 120, w = 30 + r() * 50; rocks += '<ellipse cx="' + x.toFixed(0) + '" cy="' + y.toFixed(0) + '" rx="' + w.toFixed(0) + '" ry="' + (w * 0.35).toFixed(0) + '" style="fill:none;stroke:var(--soil-line);stroke-width:3"/>'; }
    const flag = (x) => '<g transform="translate(' + x + ' ' + padY + ')"><rect x="-3" y="-110" width="6" height="110" rx="3" style="fill:var(--second)"/><path d="M3 -108 L60 -92 L3 -76 Z" style="fill:var(--accent)"/></g>';
    return '<g class="' + cls + '"><defs><pattern id="' + id + '" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="22" height="22" style="fill:var(--soil)"/><rect width="3" height="22" style="fill:var(--soil-line)"/></pattern></defs>' +
      '<path d="' + top + ' L1920 1080 L0 1080 Z" fill="url(#' + id + ')"/>' + rocks +
      '<path d="' + top + '" style="fill:none;stroke:var(--second);stroke-width:6;stroke-linejoin:round;stroke-linecap:round"/>' +
      '<path d="M' + (padX - 150) + ' ' + (padY + 2) + ' H' + (padX + 150) + '" style="stroke:var(--main);stroke-width:12;stroke-linecap:round"/>' +
      flag(padX - 150) + flag(padX + 150) + '</g>';
  },
  // The lander: feet on y=0, centre at x=0. Flame groups: cls-main (under), cls-left / cls-right (side jets).
  lander(cls, s) {
    s = s || 1;
    return '<g class="' + cls + '"><g transform="scale(' + s + ')">' +
      '<g class="' + cls + '-main" style="transform-origin:0px -40px"><path d="M-22 -40 Q0 40 22 -40 Z" style="fill:var(--flame)"/><path d="M-11 -40 Q0 10 11 -40 Z" style="fill:var(--accent)"/></g>' +
      '<g class="' + cls + '-left" style="transform-origin:-66px -86px"><path d="M-66 -94 L-112 -86 L-66 -78 Z" style="fill:var(--accent)"/></g>' +
      '<g class="' + cls + '-right" style="transform-origin:66px -86px"><path d="M66 -94 L112 -86 L66 -78 Z" style="fill:var(--accent)"/></g>' +
      '<path d="M-40 -46 L-70 0 M40 -46 L70 0 M-56 -24 L-30 -46 M56 -24 L30 -46" style="stroke:var(--second);stroke-width:7;stroke-linecap:round;fill:none"/>' +
      '<path d="M-86 0 H-54 M54 0 H86" style="stroke:var(--second);stroke-width:8;stroke-linecap:round"/>' +
      '<rect x="-30" y="-52" width="60" height="14" rx="4" style="fill:var(--deep)"/>' +
      '<path d="M-66 -52 L-50 -118 H50 L66 -52 Z" style="fill:var(--main)"/>' +
      '<path d="M-66 -52 L-50 -118 H-30 L-40 -52 Z" style="fill:var(--soft);opacity:.45"/>' +
      '<rect x="-66" y="-60" width="132" height="10" rx="4" style="fill:var(--deep)"/>' +
      '<circle cy="-86" r="18" style="fill:var(--ground);stroke:var(--second);stroke-width:5"/><circle cx="-5" cy="-91" r="6" style="fill:var(--warm)"/>' +
      '<rect x="-8" y="-134" width="16" height="18" rx="4" style="fill:var(--second)"/>' +
      '</g></g>';
  },
  // The model: 30 thin slabs, bottom = layer 1. Each slab is <g class="cls-L{n}">, n from 1.
  stack(cls, x, y, w, h) {
    const gap = 4, sh = (h - gap * 29) / 30;
    let s = '<g class="' + cls + '">';
    for (let i = 1; i <= 30; i++) {
      const top = y + h - i * (sh + gap) + gap;
      s += '<g class="' + cls + '-L' + i + '"><rect x="' + x + '" y="' + top.toFixed(1) + '" width="' + w + '" height="' + sh.toFixed(1) + '" rx="4" style="fill:var(--soft);stroke:var(--mid);stroke-width:2"/></g>';
    }
    return s + '</g>';
  },
  slabY(y, h, i) { const gap = 4, sh = (h - gap * 29) / 30; return y + h - i * (sh + gap) + gap + sh / 2; },
};
