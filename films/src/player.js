// Stand-alone player for the notebook films: the same scene code as the Motion artifacts, no claude.ai needed.
// A scene is kit.scene(id, { init(kit), render(t, kit) }); t is seconds since the scene began.
(function () {
  const clamp = (x) => Math.max(0, Math.min(1, x));
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const eo = (x) => 1 - Math.pow(1 - x, 3);
  const ei = (x) => x * x * x;
  const eio = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const eob = (x, s) => { s = s == null ? 1.70158 : s; const c = s + 1, u = x - 1; return x <= 0 ? 0 : 1 + c * u * u * u + s * u * u; };
  const lerp = (a, b, u) => a + (b - a) * u;
  const TextFx = {
    fadeFromRight(el, t, t0) {
      if (!el) return;
      const u = eo(seg(t, t0, t0 + 0.6));
      el.style.opacity = u;
      el.style.transform = 'translateX(' + ((1 - u) * 40).toFixed(1) + 'px)';
    },
  };
  const rng = (seed) => { let a = (seed >>> 0) || 1; return () => { a = (a + 0x6D2B79F5) | 0; let x = Math.imul(a ^ (a >>> 15), 1 | a); x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; }; };
  // Count a number up to the element's own text ("3,000", "99.2%", "500") between t0 and t1.
  const count = (el, t, t0, t1, opt) => {
    if (!el) return;
    if (el.dataset.final == null) el.dataset.final = el.textContent;
    const m = el.dataset.final.match(/^(\D*?)(-?[\d,]*\.?\d+)(.*)$/);
    if (!m) return;
    const end = parseFloat(m[2].replace(/,/g, '')), dec = (m[2].split('.')[1] || '').length, comma = m[2].includes(',');
    const from = opt && opt.from != null ? opt.from : 0, v = lerp(from, end, eio(seg(t, t0, t1)));
    let s = v.toFixed(dec);
    if (comma) s = Number(s).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
    el.textContent = m[1] + s + m[3];
  };
  const h = (html) => { const tp = document.createElement('template'); tp.innerHTML = html.trim(); return tp.content; };
  const defs = {};
  window.kit = { seg, eo, ei, eio, eob, lerp, TextFx, rng, count, h, scene(id, def) { defs[id] = def; }, score() {} };

  window.startFilm = function (film) {
    const stage = document.getElementById('stage'), scenes = [];
    let start = 0;
    film.scenes.forEach((s) => {
      const def = defs[s.id];
      if (!def) { console.error('missing scene', s.id); return; }
      const el = document.createElement('div');
      el.className = 'scene';
      stage.appendChild(el);
      const k = Object.create(window.kit);
      k.stage = el;
      const self = Object.create(def);
      def.init.call(self, k);
      scenes.push({ ...s, el, k, self, start });
      start += s.dur;
    });
    const total = start;
    const bar = document.getElementById('bar'), fill = document.getElementById('fill'), label = document.getElementById('label'), btn = document.getElementById('play'), marks = document.getElementById('marks');
    scenes.forEach((s) => {
      const m = document.createElement('div');
      m.className = 'mark'; m.style.left = (s.start / total * 100) + '%'; m.title = s.name;
      marks.appendChild(m);
    });
    let t = 0, playing = true, last = null, shown = null;
    const fmt = (x) => Math.floor(x / 60) + ':' + String(Math.floor(x % 60)).padStart(2, '0');
    const draw = () => {
      const tt = Math.min(t, total - 1e-6);
      const s = scenes.find((x) => tt >= x.start && tt < x.start + x.dur) || scenes[scenes.length - 1];
      if (shown !== s) { if (shown) shown.el.style.display = 'none'; s.el.style.display = 'block'; shown = s; }
      try { s.self.render.call(s.self, tt - s.start, s.k); } catch (e) { console.error(s.id, e); }
      fill.style.width = (t / total * 100) + '%';
      label.textContent = (scenes.indexOf(s) + 1) + '/' + scenes.length + ' · ' + s.name + '   ' + fmt(t) + ' / ' + fmt(total);
      btn.textContent = playing ? '❚❚' : '▶';
    };
    const tick = (now) => {
      if (playing) {
        if (last != null) t += (now - last) / 1000;
        if (t >= total) { t = total; playing = false; }
      }
      last = now; draw(); requestAnimationFrame(tick);
    };
    const seek = (x) => { t = Math.max(0, Math.min(total, x)); last = null; draw(); };
    btn.onclick = () => { if (t >= total) t = 0; playing = !playing; last = null; };
    const fromBar = (e) => { const r = bar.getBoundingClientRect(); seek((e.clientX - r.left) / r.width * total); };
    bar.addEventListener('pointerdown', (e) => { fromBar(e); const mv = (ev) => fromBar(ev); window.addEventListener('pointermove', mv); window.addEventListener('pointerup', () => window.removeEventListener('pointermove', mv), { once: true }); });
    window.addEventListener('keydown', (e) => {
      if (e.code === 'Space') { e.preventDefault(); btn.onclick(); }
      else if (e.code === 'ArrowRight') { const n = scenes.find((s) => s.start > t + 0.01); seek(n ? n.start : total); }
      else if (e.code === 'ArrowLeft') { const p = [...scenes].reverse().find((s) => s.start < t - 0.3); seek(p ? p.start : 0); }
      else if (e.key === 'f') { document.documentElement.requestFullscreen?.(); }
    });
    const fit = () => {
      const w = window.innerWidth, hgt = window.innerHeight - 80, sc = Math.min(w / 1920, hgt / 1080);
      stage.style.transform = 'translate(' + ((w - 1920 * sc) / 2) + 'px,0) scale(' + sc + ')';
    };
    window.addEventListener('resize', fit); fit();
    const jump = /[#&]t=([\d.]+)/.exec(location.hash);          // film.html#t=40 opens paused at 40 s
    if (jump) { t = Math.min(total, parseFloat(jump[1])); playing = false; }
    // film.html?render: no controls, stage at 1920x1080, frames driven by window.__film.seek(t) (films/render.py).
    // Past the film's end, the credit card holds the screen.
    const endcard = document.getElementById('endcard');
    if (/render/.test(location.search)) {
      playing = false;
      document.body.classList.add('render');
      stage.style.transform = 'none';
      window.removeEventListener('resize', fit);
      window.__film = { total, seek(x) { t = x; const tt = Math.min(x, total - 1e-6); const s = scenes.find((c) => tt >= c.start && tt < c.start + c.dur) || scenes[scenes.length - 1];
        if (shown !== s) { if (shown) shown.el.style.display = 'none'; s.el.style.display = 'block'; shown = s; }
        s.self.render.call(s.self, tt - s.start, s.k);
        if (endcard) endcard.style.opacity = Math.max(0, Math.min(1, (x - total) / 0.5)); } };
      return;
    }
    requestAnimationFrame(tick);
  };
})();
