W.barScene('digits', {
  dur: 6.5, tag: 'คอขวด', title: 'LLM อ่านตัวเลข<br>ไม่เก่ง',
  sub: 'tokenizer หั่นตัวเลขเป็นทีละหลัก: <span class="mono" style="white-space:nowrap">-12 → - 1 2</span><br>ผู้เรียนแบบเดียวกัน แต่ป้อนตัวเลขตรง ๆ เก่งกว่า',
  rows: [['LLM อ่านข้อความ (ครูเดิม · L20)', 37, 'var(--mid)'], ['ป้อนตัวเลขตรง ๆ (ไม่มี LLM)', 46, 'var(--main)']],
  note: 'ปัญหาอยู่ที่ "การอ่าน" ไม่ใช่วิธีแก้ weight', y0: 420, gap: 180,
});
