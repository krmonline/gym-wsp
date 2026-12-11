W.barScene('digits', {
  dur: 6.5, tag: 'bottleneck', title: 'The LLM reads<br>numbers poorly',
  sub: 'The tokenizer splits numbers into digits: <span class="mono" style="white-space:nowrap">-12 → - 1 2</span><br>The same learner fed raw numbers does better',
  rows: [['LLM reads text (heuristic teacher · L20)', 37, 'var(--mid)'], ['raw numbers in (no LLM)', 46, 'var(--main)']],
  note: 'The problem is the "reading", not the weight edit', y0: 420, gap: 180,
});
