W.barScene('rl', {
  dur: 6, tag: 'reinforcement learning', title: 'RL from the<br>game score',
  sub: 'Start from the teacher-taught edit, then let the game score teach for 6 more rounds',
  rows: [['before RL', 35, 'var(--main)'], ['after RL', 31, 'var(--mid)']],
  note: 'No help: little data (48 games/round), and a signal only at the end of a game', y0: 420, gap: 180,
});
