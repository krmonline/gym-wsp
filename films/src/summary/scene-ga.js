W.barScene('ga', {
  dur: 6.5, tag: 'no hand-written teacher', title: 'Let a GA build the teacher',
  sub: 'Evolve a small MLP (212 values) from the game score alone · 6 CPU minutes',
  rows: [['hand-written heuristic teacher', 43, 'var(--mid)'], ['GA teacher', 45, 'var(--main)'], ['PSO teacher', 19, 'var(--faint)']],
  note: 'GA beats the hand-written teacher · PSO did not converge', y0: 360, gap: 160,
});
