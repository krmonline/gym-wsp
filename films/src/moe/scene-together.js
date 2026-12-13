W.barScene('together', {
  dur: 7, tag: '50 fresh games each', title: 'Together = alone',
  sub: 'Both experts installed: each game scores exactly what its own expert scored by itself',
  rows: [['LunarLander · its expert only', 30, 'var(--mid)', '30/50 landed'], ['LunarLander · both experts', 30, 'var(--main)', '30/50 landed'],
         ['CartPole · its expert only', 50, 'var(--mid)', '50/50 · 500 steps'], ['CartPole · both experts', 50, 'var(--main)', '50/50 · 500 steps'],
         ['no tag, both games', 0, 'var(--faint)', '0/10 · like base']],
  note: 'The other expert moves the action logits by less than 0.013', y0: 300, gap: 140, step: 0.45,
});
