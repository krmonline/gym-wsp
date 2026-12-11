# LunarLander: 8 ค่า, 4 action, ครูไม่เป็นเส้นตรง

[English](README.md) · **ภาษาไทย**

ต่อจาก [MountainCar](../mountaincar/README.th.md) โมเดลเดิม (SmolLM2-135M-Instruct) แก้แค่ 4 แถวของ `lm_head` ไม่มีการเทรน

```bash
cd lunarlander
python lunarlander_wsp.py                         # DAgger 8 รอบ มีข้อห้าม (~2 นาที)
python lunarlander_wsp.py --no-controls --save edit_nocontrols.npz
python record_replay.py edit_nocontrols.npz lunarlander_replay.html
python lunarlander_gate.py --save gate_edit.npz   # neuron ประตูใน MLP layer สุดท้าย (~5 นาที)
python record_replay.py edit_nocontrols.npz lunarlander_replay.html --gate gate_edit.npz
python layer_probe.py                             # วัดว่าแต่ละ layer อ่านสถานะได้แค่ไหน
```

- **สถานะ** 8 ค่า (x, y, vx, vy, มุม, ความเร็วหมุน, ขาซ้าย, ขาขวา) คูณ 20 ปัดเป็นจำนวนเต็ม เขียนเป็น `3 28 -5 -12 1 0 0 0:`
- **action** `"0"` ไม่ทำอะไร · `"1"` เครื่องซ้าย · `"2"` เครื่องหลัก · `"3"` เครื่องขวา
- **ครู** heuristic ของ gymnasium บนตัวเลขที่ปัดแล้ว (ได้เฉลี่ยราว 256–263, ลงจอด ≥200 ได้ 19/20)

## ผล (20 เกมทดสอบ seed 1000–1019)

| | ลงจอด (≥200) | คะแนนเฉลี่ย | ข้อความทั่วไปเหมือนเดิม |
|---|---|---|---|
| ก่อนแก้ | 0/20 | −325 | 100% |
| แก้ครั้งเดียว (ข้อมูลจากครูขับ) | 0/10 | −266 | 2.0% |
| **DAgger 8 รอบ ไม่มีข้อห้าม** | **11/20** | 137 | 3.6% |
| DAgger ข้อห้าม ×0.1 | 10/20 | 142 | 34.4% |
| DAgger ข้อห้าม ×0.3 | 2/20 | 41 | 52.7% |
| DAgger ข้อห้าม ×1 | 5/20 | 65 | 77.8% |
| **neuron ประตู + DAgger 14 รอบ** | **14/20** | 190 | **99.8%** (KL 0.0001) |
| ครู | 19/20 | 256 | – |

20 เกมยังแกว่งได้ (เช่น ×0.3 ต่ำกว่า ×1) วัดซ้ำบน 50 เกมใหม่ (seed 2000–2049):

| | ลงจอด (50 เกมใหม่) |
|---|---|
| lm_head DAgger ไม่มีข้อห้าม | 30/50 |
| neuron ประตู | 21/50 |
| ครู | 48/50 |

ประตูเสียเกมไปบ้าง (42% เทียบกับ 60%) แต่ข้อความทั่วไปแทบไม่เปลี่ยน ส่วน lm_head ต้องแลกเกือบทั้งหมด

## neuron ประตู (`lunarlander_gate.py`)

ไม่แตะ lm_head เพิ่ม neuron 4 ตัวใน MLP ของชั้นสุดท้าย (layer 30 นับจาก 1 · `layers[29]` ในโค้ด, 1536 → 1540) ตัวละ action:

```
neuron a = SiLU(g·x) × (u_a·x)      x = input ของ MLP ที่ token สุดท้าย
```

- **g (ประตู)** ridge แยก x ของข้อความเกม (g·x ≈ 6.4–8) ออกจากข้อความทั่วไป (g·x < 0) SiLU จึงเปิดเฉพาะเกม ข้อความที่ไม่ได้ใช้ fit เปิดประตูแค่ 0.2%
- **u_a (สูตรอ่าน)** ridge ให้ neuron สร้างการเปลี่ยนคะแนนที่ต้องการ (เป้า M±4 แบบเดิม) แล้ว DAgger
- **ทิศที่เขียน (down_proj)** ทิศที่ 4 แถว action ของ lm_head อ่านเป็น +1 ให้ token a และ 0 ให้อีก 3 ตัว (หารด้วย rms ของ residual เพราะผ่าน RMSNorm สุดท้าย)

lm_head ทำ "ถ้าเป็นเกมค่อยทำงาน" ไม่ได้เพราะเป็นเส้นตรง SiLU ของ MLP ทำได้ นี่คือ expert ตัวเล็ก ๆ ที่มี router ทำมือ

## เกมอย่างเดียว: แก้ layer ไหนดี (`lunarlander_game.py`)

ช่วง "ครูสอน" ก่อนไป RL ตัดเรื่องรักษาข้อความทั่วไปออก ใช้สูตรเดียวกันกับทุก layer เพื่อเทียบกัน
เพิ่ม neuron 4 ตัวแบบประตู + neuron SiLU สุ่ม K=256 ตัวใน MLP ของ layer ที่เลือก แล้ว DAgger 12 รอบ
(32 เกมต่อรอบ, เลือกรอบที่ดีที่สุดด้วย 16 เกม seed 7000, วัดผล 50 เกมใหม่ seed 2000; ครูได้ 48/50)

layer ที่ไม่ใช่ชั้นสุดท้ายต้องผ่าน layer ที่เหลือก่อนถึงคะแนน จึง **วัด** Jacobian ของ 4 คะแนน action
เทียบกับ residual หลัง layer นั้น (backward 4 ครั้ง ไม่แก้ weight) แล้วถือว่าเป็นเส้นตรง
"เพี้ยน" = ส่วนที่การเขียนรั่วไปโดน action อื่น เทียบกับส่วนที่ตั้งใจ

| layer | เพี้ยน | ลงจอด (seed 1, 2) | ข้อความคงเดิม |
|---|---|---|---|
| 5 | 123% | 0/50, 0/50 | 0–4% |
| 10 | 53% | 0/50, 1/50 | 0–3% |
| 20 | 21% | 33/50, 19/50 | 5–12% |
| 30 | 0.1% | 30/50, 24/50 | 9–10% |

สองชั้น: แช่แข็ง edit แรก (`--base-edit`) แล้ว fit layer 30 ทับด้วย DAgger อีกรอบ

| แบบ | seed 2000 (ครู 48/50) | seed 9000 (ครู 43/50) |
|---|---|---|
| L30 ชั้นเดียว (s1, s2) | 30, 24 | 24, 25 |
| L30 → L30 (2 แบบ) | 37, 37 | 27, 31 |
| L20 ชั้นเดียว (s1, s2) | 33, 19 | **37**, 22 |
| L20 s1 → L30 (2 seed) | 44, 40 | 37, 35 |

seed 2000 คือชุดที่รายงานไว้ตอนแรก ส่วน seed 9000 เป็นเกมใหม่ที่ไม่เคยใช้ตัดสินอะไรเลย
**บนชุดใหม่ L30 ที่ทับบน L20 ไม่ได้ช่วย** (37 → 37, 35) ตัวเลข 44/50 มาจาก L20 seed ที่บังเอิญดี
บวกกับ seed 2000 ที่ง่ายกว่า ไม่ใช่จากการแก้สองชั้น

กฎที่ได้ (1–2 seed ต่อแบบ ผลแกว่งราว ±5 เกม):

1. **วัด "เพี้ยน" ก่อนลงมือ** แก้แบบสมการครั้งเดียวได้เฉพาะ layer ที่การเขียนยังเกือบเป็นเส้นตรง (ราว < 20%)
   layer 5 และ 10 อ่านเกมได้ดี (`layer_probe.py`) แต่เขียนลงไปไม่ได้ ปัญหาอยู่ที่ทางออก ไม่ใช่ทางเข้า
2. **ชั้นเดียวใช้ layer 30** แม่นตรง ๆ และนิ่ง (24–30) layer 20 แกว่งมาก (22–37): ถ้าใช้ต้องลองหลาย seed แล้วคัด
3. **fit ทับอีกรอบช่วยเล็กน้อย** (L30 → L30 ได้ +3 ถึง +6 บนชุดใหม่) สองชั้นไม่ได้ให้อะไรเพิ่มที่วัดได้
4. **ชั้นล่างจริง ๆ ต้องใช้วิธีที่รู้ว่าไม่เป็นเส้นตรง** เช่น gradient หลายก้าว หรือ RL ไม่ใช่ ridge ครั้งเดียว

```
python lunarlander_game.py --layer 20 --save game_L20_K256.npz
python lunarlander_game.py --layer 30 --base-edit game_L20_K256.npz --save game_L20_L30.npz
```

ลองเอง (`try_edit.py`, ใส่ edit ตามลำดับ ล่างก่อนบน):

```
python try_edit.py game_L20_K256.npz game_L20_L30.npz --watch --verbose   # เปิดหน้าต่างดู 3 เกม
python try_edit.py game_L20_K256.npz game_L20_L30.npz --games 50 --seed 9000
python try_edit.py --teacher --games 50 --seed 9000                        # ครู บน seed เดียวกัน
python try_edit.py game_L20_K256.npz game_L20_L30.npz --text "The capital of France is"
```

บน seed 9000–9049: L20+L30 ได้ 37/50 เท่ากับ L20 ชั้นเดียว ครูได้ 43/50 (ชุดนี้ยากกว่า 2000+ ที่ครูได้ 48/50)
ข้อความทั่วไปพัง: "The capital of France is" → "1222 2222…"

## prompt มีชื่อค่า, RL และครู GA

ทุกแบบใช้สูตรเกมอย่างเดียวที่ layer 30 (4 neuron ประตู + 256 SiLU สุ่ม) วัดบน 50 เกมใหม่ seed 9000

| แบบ | ลงจอด | หมายเหตุ |
|---|---|---|
| prompt ตัวเลขล้วน `3 28 -5 …:` | 25/50 | |
| prompt มีชื่อค่า `x=3 y=28 vx=-5 …:` | **35/50** | `game_L30_named.npz` (`prompt_formats.py`, `prompt_probe.py`) |
| + RL จากคะแนนเกม (fitted Q) | 31/50 | `rl_named.npz` ไม่มีครู ไม่ช่วย (val 43/50 แต่ test ตก) |
| ครู heuristic ของ Gymnasium | 43/50 | ตก 3 |
| ครู PSO (MLP 8→16→4) | 19/50 | `pso_teacher.npz` ตก 25 |
| **ครู GA** (MLP 8→16→4, 212 ค่า) | **45/50** | `ga_teacher.npz` ประชากร 128, 300 รุ่น, 16 เกมใหม่ต่อรุ่น, ~6 นาทีบน CPU |
| LLM + ชื่อค่า เรียนจากครู GA (12 รอบ) | **41/50** | `game_L30_named_ga.npz` **ไม่ตกเลย** |
| เหมือนกัน 20 รอบ | 41/50 | ดีที่สุดที่รอบ 12 เพิ่มรอบไม่ช่วย |
| ตัวเรียนเดียวกันแต่ป้อนตัวเลขตรง ๆ (ไม่มี LLM) | 46/50 | `raw_baseline.py` เพดานของสูตร (กับครู heuristic) |

- ครู GA และ PSO อ่านตัวเลขปัดแบบเดียวกับที่ LLM เห็น (`ll.quant`) จึงใช้เป็นครูของ DAgger ได้ตรง ๆ
- ข้อความทั่วไป: top-1 เหมือนเดิมแค่ 6.8% สูตรนี้ **ไม่ได้** รักษาข้อความ (ต่างจาก `lunarlander_gate.py` ที่ได้ 99.8%)

```
python ga_teacher.py --gens 300 --pop 128 --episodes 16 --save ga_teacher.npz
python lunarlander_game.py --layer 30 --teacher ga_teacher.npz --save game_L30_named_ga.npz
python draw_mlp.py ga_teacher.npz mlp_weights.html          # ดูหน้าตา weight ของครู
```

ภาพอธิบาย (`.html` + `.png`): `teacher_student` (ครูกับนักเรียน), `ridge_write` (ridge เขียนลง weight),
`layer30_where` (gate/up/down/x อยู่ตรงไหน), `mlp_weights` (weight ของครู GA) · หน้ารวม: [`../films/index.html`](../films/index.html)

## สิ่งที่ได้เรียนรู้

1. **แก้ครั้งเดียวพังเพราะสถานะที่ไม่เคยเห็น** บนข้อมูลจากครู สูตรตรงกับครู 91% แต่ตอนโมเดลขับเองตรงแค่ 7–19% พลาดนิดเดียวก็ไปที่ที่ครูไม่เคยพาไป
2. **DAgger (feedback loop)** โมเดลที่แก้แล้วขับเอง → ครูเฉลยทุกสถานะที่ไปเจอ → ต่อท้ายข้อมูล → ridge ใหม่ ทุกรอบยังเป็นสมการครั้งเดียว ไม่มี gradient และไม่ใช้ reward
3. **lm_head เดียวได้เกมหรือได้ข้อความ ไม่ได้ทั้งสองอย่าง** ต่างจาก MountainCar เพราะเกมต้องใช้หลายทิศใน h ที่ข้อความทั่วไปก็ใช้ การแก้แบบเส้นตรงจึง "ปิด" ตัวเองตอนเจอข้อความทั่วไปไม่ได้
4. **ครูเป็น argmax ของ 4 คะแนนเชิงเส้น** (`0.05`, `angle_todo`, `hover_todo`, `−angle_todo`) ยกเว้นตอนขาแตะพื้นกับตัดมุมที่ 0.4 ถ้าอ่านสถานะได้สมบูรณ์ สูตรเชิงเส้นล้วนลงจอดได้ราว 9/20
5. **ข้อมูลไม่ได้หายที่ layer ไหนเป็นพิเศษ** (`layer_probe.py`) โมเดลอ่านตัวเลขเสร็จตั้งแต่ layer 3–5 (มุม R² 0.92, ความเร็วหมุน 0.86) แล้วค่อย ๆ จางลงถึง layer 30 (0.86, 0.70) ทุก layer อ่านการตัดสินใจของครูได้ 92–93% การย้ายไปแก้ layer อื่นเพื่อ "อ่านให้ชัดขึ้น" จึงได้เพิ่มน้อย

## ไฟล์

```
lunarlander_wsp.py        สคริปต์หลัก (DAgger, --no-controls, --control-weight, --save)
record_replay.py          บันทึก 1 เกม 4 แบบ (ก่อนแก้ / แก้ครั้งเดียว / หลัง DAgger / ครู) เป็น HTML
replay_template.html      แม่แบบของหน้า replay
lunarlander_replay.html   หน้า replay seed 1000 (5 ช่อง รวมประตู) พร้อมกราฟ DAgger และกราฟเกม vs ข้อความ
edit_nocontrols.npz       C, e ของรอบแรกและรอบสุดท้าย + log ของ DAgger (ไม่มีข้อห้าม)
lunarlander_gate.py       neuron ประตูใน MLP layer สุดท้าย + DAgger
gate_edit.npz             g, U, D ของ neuron ประตู + log
layer_probe.py            R² ของสถานะจาก h ทุก layer
lunarlander_game.py       เกมอย่างเดียว: neuron ใน layer ใดก็ได้ (--layer), สองชั้น (--base-edit)
game_L30_K256.npz         edit layer 30 (30/50)
game_L20_K256.npz         edit layer 20 (33/50)
game_L20_L30.npz          L20 + L30 ทับ (44/50 บน seed 2000, 37/50 บน seed 9000)
try_edit.py               ลองเอง: ดูเล่นในหน้าต่าง, วัดบน seed ใดก็ได้, เทียบข้อความ
prompt_formats.py         รูปแบบ prompt (ตัวเลขล้วน, ชื่อค่า, ...) · prompt_probe.py วัดว่าแบบไหนอ่านง่าย
game_L30_named.npz        edit layer 30 + prompt มีชื่อค่า (35/50)
lunarlander_rl.py         RL แบบ fitted Q จากคะแนนเกม → rl_named.npz (31/50)
lunarlander_rollout.py    RL แบบ rollout 4 action ต่อสถานะ · lunarlander_memory.py เล่นเองแล้วจำเกมที่ลงได้ (ทดลอง)
ga_teacher.py             ครู GA → ga_teacher.npz (45/50) · pso_teacher.py ครู PSO → pso_teacher.npz (19/50)
game_L30_named_ga.npz     LLM เรียนจากครู GA (41/50, ไม่ตก) · game_L30_named_ga20.npz 20 รอบ (41/50)
raw_baseline.py           ตัวเรียนเดียวกันป้อนตัวเลขตรง ๆ: เพดานของสูตร
add_replay.py             เพิ่มผู้เล่นลงหน้า replay ที่มีอยู่ (edit ซ้อนกัน หรือครู GA)
lunarlander_rl_replay.html, lunarlander_ga_replay.html   หน้า replay ของ RL และครู GA
draw_mlp.py               วาด weight ของครู GA/PSO → mlp_weights.html/.png
```
