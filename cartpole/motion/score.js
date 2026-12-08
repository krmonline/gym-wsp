kit.score(function (S, T) {
  S.tempo(120, { t0: 0.5 });   // a beat every 0.5 s, so every cut lands on a beat
  S.program('pad', 'pad', { rev: 0.6 }); S.program('bass', 'bass'); S.program('mal', 'marimba', { rev: 0.3 }); S.program('gl', 'glock', { rev: 0.5 });
  const prog = [['C3', 'E3', 'G3'], ['A2', 'E3', 'C4'], ['F2', 'C3', 'A3'], ['G2', 'D3', 'B3']];
  for (let b = 0, i = 0; b < 56; b += 4, i++) {
    const vel = b < 8 ? 26 : b < 48 ? 38 : 30;
    S.chord('pad', prog[i % 4], { beat: b, beats: 4, vel });
  }
  S.note('pad', 'C3', { t: 0, dur: 0.6, vel: 20 });
  S.pattern('bass', 'x..x....', { from: 8, repeat: 10, pitch: ['C2', 'C2', 'A1', 'A1', 'F1', 'F1', 'G1', 'G1'], vel: 58 });
  S.pattern('mal', 'x.x.X.x.', { from: 20, repeat: 7, pitch: ['E5', 'G5', 'C5', 'G5', 'A4', 'E5', 'C5', 'E5', 'F4', 'A4', 'C5', 'A4', 'G4', 'B4', 'D5', 'B4'], vel: 52 });
  S.drums({ kick: 'x...x...', hat: 'oxoxoxox' }, { from: 20, repeat: 7 });
  // game: the four values pop out, then the prompt
  [0, 1, 2, 3].forEach((i) => S.fx('pop', T.game + 1.3 + i * 0.25, { vel: 50, pitch: ['C5', 'E5', 'G5', 'C6'][i] }));
  S.fx('ding', T.game + 3.35, { vel: 55 });
  // before: wires, nonsense tokens ticking, the pole falls
  S.fx('whoosh', T.before + 0.3, { dur: 0.4, vel: 30 });
  S.ticks([0, 1, 2, 3, 4, 5].map((k) => T.before + 2.6 + k * 0.45), { vel: 40 });
  S.fx('thud', T.before + 3.8, { vel: 70 });
  // teacher: one tick per row of the ledger
  S.ticks(Array.from({ length: 18 }, (_, i) => T.teacher + 0.7 + i * 0.2), { vel: 28 });
  // ridge: the line swings into place, the score lands
  S.fx('whoosh', T.ridge + 1.4, { dur: 0.8, vel: 40 });
  S.fx('chime', T.ridge + 3.9, { vel: 60 });
  // write: the two rows change
  S.fx('click', T.write + 1.25, { vel: 50 }); S.fx('click', T.write + 1.55, { vel: 50 });
  S.fx('sparkle', T.write + 2.15, { vel: 45 });
  // after: count up, then the hit as the summary lands
  S.run('gl', ['C5', 'E5', 'G5', 'C6', 'E6'], { t: T.after + 0.8, step: 0.3, vel: 44 });
  S.fx('revswell', T.after + 2.3, { dur: 1.0, vel: 45 });
  S.chord('pad', ['C3', 'G3', 'E4', 'C5'], { t: T.after + 2.3, dur: 3.2, vel: 72 });
  S.note('bass', 'C2', { t: T.after + 2.3, dur: 2.5, vel: 80 });
  S.drum('crash', { t: T.after + 2.3, vel: 60 });
  S.fx('chime', T.after + 2.3, { vel: 70 });
  S.master({ gain: -6, fadeOut: 1.5 });
});
