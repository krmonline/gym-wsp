kit.score(function (S, T) {
  S.tempo(120, { t0: 0 });   // a beat every 0.5 s; every cut (0, 4.5, 10, 15, 21, 26.5, 32) lands on a beat
  S.program('pad', 'pad', { rev: 0.6 }); S.program('bass', 'bass'); S.program('mal', 'marimba', { rev: 0.3 }); S.program('gl', 'glock', { rev: 0.5 });
  const prog = [['A2', 'E3', 'C4'], ['F2', 'C3', 'A3'], ['C3', 'E3', 'G3'], ['G2', 'D3', 'B3']];
  for (let b = 0, i = 0; b < 74; b += 4, i++) S.chord('pad', prog[i % 4], { beat: b, beats: 4, vel: b < 9 ? 24 : b < 64 ? 36 : 30 });
  S.pattern('bass', 'x..x....', { from: 20, repeat: 11, pitch: ['A1', 'A1', 'F1', 'F1', 'C2', 'C2', 'G1', 'G1'], vel: 56 });
  S.pattern('mal', 'x.x.X.x.', { from: 30, repeat: 8, pitch: ['C5', 'E5', 'A4', 'E5', 'A4', 'C5', 'F4', 'C5', 'G4', 'C5', 'E5', 'C5', 'G4', 'B4', 'D5', 'B4'], vel: 50 });
  S.drums({ kick: 'x...x...', hat: 'oxoxoxox' }, { from: 30, repeat: 8 });
  // hill: the car rocks, two values pop, merge into the prompt
  S.fx('pop', T.hill + 1.4, { vel: 48, pitch: 'E5' }); S.fx('pop', T.hill + 1.7, { vel: 48, pitch: 'G5' });
  S.fx('ding', T.hill + 2.6, { vel: 50 });
  // stuck: clock ticking, then time-out thud
  S.ticks(Array.from({ length: 8 }, (_, i) => T.stuck + 0.5 + i * 0.5), { vel: 30 });
  S.fx('thud', T.stuck + 4.3, { vel: 70 });
  // teacher: whoosh with the swings
  S.fx('whoosh', T.teacher + 1.2, { dur: 0.6, vel: 30 }); S.fx('whoosh', T.teacher + 2.6, { dur: 0.6, vel: 34 }); S.fx('whoosh', T.teacher + 3.9, { dur: 0.6, vel: 38 });
  // data: dots rain in (soft ticks), one tick per ledger row, chime as the note lands
  S.ticks(Array.from({ length: 16 }, (_, i) => T.data + 0.5 + i * 0.25), { vel: 18 });
  [0, 1, 2, 3, 4].forEach((i) => S.fx('click', T.data + 1.0 + i * 0.4, { vel: 36 }));
  S.fx('ding', T.data + 3.2, { vel: 48 });
  // targets: bars grow, then move to their targets
  [0, 1, 2, 3].forEach((i) => S.fx('pop', T.targets + 0.5 + i * 0.12, { vel: 40, pitch: ['C5', 'E5', 'G5', 'C6'][i] }));
  S.fx('whoosh', T.targets + 2.1, { dur: 0.5, vel: 40 });
  S.fx('chime', T.targets + 3.5, { vel: 55 });
  // controls: wrong answer, right answer
  S.fx('click', T.controls + 1.1, { vel: 50 }); S.fx('click', T.controls + 2.8, { vel: 50 });
  S.fx('sparkle', T.controls + 3.7, { vel: 45 });
  // flag: climb, then the hit as the car reaches the flag
  S.run('gl', ['A4', 'C5', 'E5', 'A5', 'C6'], { t: T.flag + 1.4, step: 0.45, vel: 40 });
  S.fx('revswell', T.flag + 2.7, { dur: 1.0, vel: 45 });
  S.chord('pad', ['C3', 'G3', 'E4', 'C5'], { t: T.flag + 3.7, dur: 2.8, vel: 72 });
  S.note('bass', 'C2', { t: T.flag + 3.7, dur: 2.3, vel: 80 });
  S.drum('crash', { t: T.flag + 3.7, vel: 60 });
  S.fx('chime', T.flag + 3.7, { vel: 70 });
  S.master({ gain: -6, fadeOut: 1.2 });
});
