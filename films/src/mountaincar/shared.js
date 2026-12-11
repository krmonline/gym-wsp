// The valley on the notebook. Positions are the game's own (x from -1.2 to 0.6, hill height sin(3x)*0.45+0.55).
window.W = {
  // Recorded runs of the real model, seed 1001: before the edit (every 2nd of 200 steps) and after (105 steps to the flag).
  before: [-0.48,-0.48,-0.48,-0.49,-0.5,-0.5,-0.51,-0.52,-0.52,-0.53,-0.54,-0.54,-0.55,-0.56,-0.56,-0.57,-0.57,-0.57,-0.57,-0.58,-0.58,-0.58,-0.58,-0.58,-0.58,-0.58,-0.58,-0.59,-0.59,-0.59,-0.59,-0.59,-0.59,-0.59,-0.59,-0.59,-0.6,-0.6,-0.6,-0.6,-0.6,-0.6,-0.6,-0.6,-0.6,-0.6,-0.6,-0.61,-0.61,-0.61,-0.61,-0.61,-0.61,-0.61,-0.61,-0.61,-0.61,-0.61,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.62,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63,-0.63],
  after: [-0.48,-0.48,-0.48,-0.49,-0.49,-0.5,-0.51,-0.51,-0.52,-0.53,-0.55,-0.56,-0.57,-0.59,-0.6,-0.62,-0.63,-0.65,-0.66,-0.68,-0.69,-0.71,-0.72,-0.74,-0.75,-0.77,-0.78,-0.79,-0.8,-0.81,-0.82,-0.83,-0.84,-0.84,-0.85,-0.85,-0.86,-0.86,-0.86,-0.86,-0.86,-0.86,-0.85,-0.84,-0.82,-0.81,-0.79,-0.77,-0.74,-0.71,-0.68,-0.65,-0.62,-0.58,-0.55,-0.51,-0.47,-0.43,-0.39,-0.35,-0.31,-0.27,-0.23,-0.2,-0.16,-0.12,-0.09,-0.06,-0.03,0.0,0.03,0.06,0.08,0.11,0.13,0.15,0.17,0.19,0.21,0.22,0.24,0.25,0.27,0.28,0.29,0.3,0.31,0.32,0.33,0.34,0.35,0.36,0.37,0.38,0.39,0.4,0.41,0.42,0.43,0.44,0.45,0.46,0.47,0.48,0.49,0.51],
  // Position along a recorded run at fraction f (0..1), eased between samples.
  at(run, f) {
    const i = Math.max(0, Math.min(run.length - 1, f * (run.length - 1))), a = Math.floor(i), b = Math.min(run.length - 1, a + 1);
    return run[a] + (run[b] - run[a]) * (i - a);
  },
  // A valley drawn into box {x, w, base, h}: returns markup plus the mapping from game x to the page.
  valley(cls, box) {
    const hy = (p) => Math.sin(3 * p) * 0.45 + 0.55;
    const px = (p) => box.x + (p + 1.2) / 1.8 * box.w, py = (p) => box.base - hy(p) * box.h;
    let top = '';
    for (let p = -1.2; p <= 0.6001; p += 0.02) top += (top ? ' L' : 'M') + px(p).toFixed(1) + ' ' + py(p).toFixed(1);
    let ticks = '';
    for (let p = -1.15; p < 0.6; p += 0.07) { const x = px(p), y = py(p); ticks += 'M' + x.toFixed(1) + ' ' + (y + 6).toFixed(1) + ' l-6 14 M' + (x + 10).toFixed(1) + ' ' + (y + 6).toFixed(1) + ' l-6 14 '; }
    const fx = px(0.5), fy = py(0.5);
    const markup = '<g class="' + cls + '"><defs><pattern id="' + cls + '-hatch" width="22" height="22" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="22" height="22" style="fill:var(--soil)"/><rect width="3" height="22" style="fill:var(--soil-line)"/></pattern></defs>' +
      '<path d="' + top + ' L' + (box.x + box.w) + ' 1080 L' + box.x + ' 1080 Z" fill="url(#' + cls + '-hatch)"/>' +
      '<path d="' + top + '" style="fill:none;stroke:var(--second);stroke-width:6;stroke-linecap:round;stroke-linejoin:round"/>' +
      '<path d="' + ticks + '" style="fill:none;stroke:var(--mid);stroke-width:3;stroke-linecap:round"/>' +
      '<g class="' + cls + '-flag" transform="translate(' + fx.toFixed(1) + ' ' + fy.toFixed(1) + ')"><rect x="-4" y="-150" width="8" height="150" rx="3" style="fill:var(--second)"/><path class="' + cls + '-pennant" d="M4 -148 L86 -126 L4 -104 Z" style="fill:var(--accent)"/><circle cy="-152" r="8" style="fill:var(--second)"/></g></g>';
    const slope = (p) => -Math.cos(3 * p) * 3 * 0.45 * box.h / (box.w / 1.8);
    return { markup, px, py, place(el, p) { const a = Math.atan(slope(p)) * 180 / Math.PI; el.setAttribute('transform', 'translate(' + px(p).toFixed(1) + ' ' + py(p).toFixed(1) + ') rotate(' + a.toFixed(2) + ')'); } };
  },
  // The car: wheels on y=0, body above. A scene places it on the slope with valley.place.
  car(cls, s) {
    s = s || 1;
    return '<g class="' + cls + '"><g transform="scale(' + s + ')">' +
      '<rect x="-62" y="-62" width="124" height="38" rx="10" style="fill:var(--main)"/>' +
      '<path d="M-34 -62 L-22 -88 H26 L40 -62 Z" style="fill:var(--deep)"/>' +
      '<path d="M-18 -82 H20 L30 -64 H-26 Z" style="fill:var(--warm)"/>' +
      '<rect x="-62" y="-62" width="124" height="9" rx="4" style="fill:var(--mid)"/>' +
      '<rect x="50" y="-50" width="12" height="8" rx="3" style="fill:var(--accent)"/>' +
      [-36, 36].map((x) => '<circle cx="' + x + '" cy="-16" r="16" style="fill:var(--second)"/><circle cx="' + x + '" cy="-16" r="5" style="fill:var(--ground)"/>').join('') +
      '</g></g>';
  },
};
