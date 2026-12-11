W.barScene('ladder', {
  dur: 7, tag: 'LunarLander · 50 games, seed 9000+', title: 'Results',
  sub: 'The LLM climbs step by step',
  rows: [['raw numbers + heuristic teacher', 25, 'var(--faint)'], ['+ named values', 35, 'var(--mid)'], ['+ GA teacher', 41, 'var(--main)', '41/50 · 0 crashes'], ['reference: heuristic teacher alone', 43, 'var(--warm)']],
  note: 'The 135M LLM nearly matches the hand-written teacher', y0: 330, gap: 150, step: 0.7,
});
