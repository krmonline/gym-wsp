// The notebook bench. Scenes stage these drawings; none redraws one.
window.W = {
  // The cart sits with its wheels on y=0; its pole hangs from (0,-74) in its own group, so a scene tilts it by one rotate.
  cart(cls) {
    return '<g class="' + cls + '">' +
      '<ellipse cx="0" cy="4" rx="110" ry="10" style="fill:rgba(0,0,0,.12)"/>' +
      '<rect x="-92" y="-76" width="184" height="56" rx="10" style="fill:var(--main)"/>' +
      '<rect x="-92" y="-76" width="184" height="12" rx="6" style="fill:var(--mid)"/>' +
      '<path d="M-78 -40 H-30 M30 -40 H78" style="stroke:var(--deep);stroke-width:4;stroke-linecap:round"/>' +
      [-56, 56].map((x) => '<circle cx="' + x + '" cy="-16" r="17" style="fill:var(--second)"/><circle cx="' + x + '" cy="-16" r="5" style="fill:var(--ground)"/>').join('') +
      '<g class="' + cls + '-pole" transform="translate(0 -76)">' +
        '<rect x="-8" y="-300" width="16" height="304" rx="8" style="fill:var(--accent)"/>' +
        '<path d="M-3 -288 V-14" style="stroke:var(--warm);stroke-width:3;stroke-linecap:round;opacity:.8"/>' +
        '<circle r="13" style="fill:var(--second)"/><circle r="4" style="fill:var(--accent)"/></g></g>';
  },
  // The rail, with a tick every 0.4 units and a stop at each end (x = ±2.4).
  track(x0, x1, y) {
    let s = '<g class="track"><rect x="' + x0 + '" y="' + y + '" width="' + (x1 - x0) + '" height="8" rx="4" style="fill:var(--second)"/>';
    for (let x = x0 + 40; x < x1; x += 80) s += '<path d="M' + x + ' ' + (y + 14) + ' v14" style="stroke:var(--faint);stroke-width:3"/>';
    return s + [x0, x1].map((x) => '<rect x="' + (x - 6) + '" y="' + (y - 40) + '" width="12" height="48" rx="4" style="fill:var(--faint)"/>').join('') + '</g>';
  },
  // The model: 30 thin slabs stacked like a deck of punched cards, lit from the top left.
  model(cls, w) {
    w = w || 300;
    let s = '<g class="' + cls + '"><rect x="-20" y="-500" width="' + (w + 40) + '" height="520" rx="20" style="fill:var(--soft)"/>';
    for (let i = 0; i < 30; i++) {
      const y = -i * 16;
      s += '<g class="' + cls + '-L"><rect x="0" y="' + (y - 12) + '" width="' + w + '" height="12" rx="4" style="fill:color-mix(in srgb, var(--main) ' + (40 + (i % 3) * 12) + '%, var(--ground))"/>' +
        '<rect x="8" y="' + (y - 10) + '" width="' + (w * 0.3) + '" height="3" rx="1.5" style="fill:var(--ground);opacity:.5"/></g>';
    }
    return s + '</g>';
  },
  // A hidden-state strip: n cells whose shade is a seeded value, standing for 576 numbers.
  vec(kit, cls, n, seed, w, h) {
    const r = kit.rng(seed), cw = w / n;
    let s = '<g class="' + cls + '"><rect x="-6" y="-6" width="' + (w + 12) + '" height="' + (h + 12) + '" rx="8" style="fill:var(--ground);stroke:var(--second);stroke-width:3"/>';
    for (let i = 0; i < n; i++) {
      const v = r();
      s += '<rect x="' + (i * cw + 1).toFixed(1) + '" y="0" width="' + (cw - 2).toFixed(1) + '" height="' + h + '" style="fill:color-mix(in srgb, ' + (v > 0.5 ? 'var(--main)' : 'var(--accent)') + ' ' + Math.round(20 + Math.abs(v - 0.5) * 150) + '%, var(--ground))"/>';
    }
    return s + '</g>';
  },
  // lm_head: a tall sheet of rows, one per token, painted by a pattern so 49,152 rows cost nothing.
  matrix(cls, w, h) {
    return '<g class="' + cls + '"><defs><pattern id="' + cls + '-rows" width="' + w + '" height="10" patternUnits="userSpaceOnUse"><rect width="' + w + '" height="10" style="fill:var(--soft)"/><rect y="8" width="' + w + '" height="2" style="fill:var(--ground)"/></pattern></defs>' +
      '<rect x="8" y="8" width="' + w + '" height="' + h + '" rx="10" style="fill:var(--faint);opacity:.4"/>' +
      '<rect width="' + w + '" height="' + h + '" rx="10" fill="url(#' + cls + '-rows)" style="stroke:var(--second);stroke-width:3"/></g>';
  },
  // Pole angle for a falling or balanced pole, worked out from t alone.
  wobble(t, seed) {
    return 3.2 * Math.sin(t * 2.1 + seed) + 1.6 * Math.sin(t * 3.7 + seed * 2);
  },
};
