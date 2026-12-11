W.barScene('named', {
  dur: 6, tag: 'prompt', title: 'Name the<br>numbers',
  sub: '<span class="mono" style="font-size:30px">3 28 -5 -12 1 0 0 0:</span><br>↓<br><span class="mono" style="font-size:30px;color:var(--main)">x=3 y=28 vx=-5 vy=-12 …:</span>',
  rows: [['raw numbers · L30', 25, 'var(--mid)'], ['named values · L30', 35, 'var(--main)']],
  note: 'Changing only the input format: +10 games', y0: 420, gap: 180,
});
