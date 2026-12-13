# gym-wsp: ให้ LLM เล่นเกม Gymnasium ด้วย Weight-Space Programming

[English](../../README.md) · **ภาษาไทย**

ให้ LLM ขนาดเล็ก (SmolLM2-135M-Instruct) เล่นเกมใน [Gymnasium](https://gymnasium.farama.org/) โดย**ไม่เทรนด้วย gradient** เขียน weight ด้วยสูตร closed-form (ridge regression) ให้โมเดลเลียนแบบ "ครู": เกมง่ายแก้ไม่กี่แถวของ `lm_head` ส่วน LunarLander **เพิ่ม neuron** เข้า MLP ของ layer 30 (weight เดิมไม่ถูกแตะ)

แนวคิดอ้างอิง: [wisp](https://github.com/centillex-labs/wisp) โดยอาจารย์ Chanwit Kaewkasi

## เกมที่ทำแล้ว

| เกม | action | แก้ lm_head | ก่อนแก้ | หลังแก้ | ข้อความทั่วไปยังเหมือนเดิม | รายละเอียด |
|---|---|---|---|---|---|---|
| CartPole-v1 | 2 | 2 แถว + bias | 27.6 step | **500/500** | ❌ เสียทุกข้อที่ทดสอบ | [cartpole/](cartpole.md) |
| MountainCar-v0 | 3 | 3 แถว + bias | ถึงธง 0/10 | **ถึงธง 10/10** | ✓ 93.7% (มีข้อห้าม) | [mountaincar/](mountaincar.md) |
| LunarLander-v3 | 4 | MLP layer 30 +4 neuron ประตู, DAgger | ลงจอด 0/20 | **ลงจอด 14/20** (50 เกมใหม่: 21/50) | ✓ 99.8% | [lunarlander/](lunarlander.md) |
| LunarLander-v3 (เกมอย่างเดียว) | 4 | MLP layer 30 +260 neuron, prompt มีชื่อค่า, DAgger กับครู GA | 0/50 | **41/50** ไม่ตกเลย (ครู GA 45/50) | ❌ 6.8% | [lunarlander/](lunarlander.md#prompt-มีชื่อค่า-rl-และครู-ga) |

**หน้ารวมทั้งหมด: [`films/index.html`](index.html)** เปิดในเบราว์เซอร์ได้เลย มีลิงก์สไลด์, Motion 4 เรื่อง (พร้อม MP4),
หน้าเล่นซ้ำจากเกมจริง 5 หน้า (พร้อม MP4), ภาพอธิบาย 4 ภาพ และตารางผลหลัก

- Motion: source อยู่ใน `films/src/<เรื่อง>/` สร้างใหม่ด้วย `python films/build.py` (เขียนหน้า index ด้วย)
- MP4 ของ Motion: `python films/render.py <เรื่อง>` · MP4 ของหน้าเล่นซ้ำ: `python films/render_replay.py <เกม หรือ .html>` (ต้องมี playwright + ffmpeg)

## ติดตั้ง

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

แต่ละเกมรันจากโฟลเดอร์ของตัวเอง ดูคำสั่งใน README ของแต่ละโฟลเดอร์

## สิ่งที่ได้เรียนรู้

1. **h มีข้อมูลสถานะเกมอยู่แล้ว** สูตรเส้นตรงอ่านออกได้ 99–100% การแก้ weight แค่เปิดทางให้ข้อมูลนั้นออกมาเป็นคำตอบ
2. **แก้น้อยไม่ได้แปลว่ากระทบน้อย** CartPole แก้แค่ 2 แถว แต่ข้อความทั่วไปเสียทุกข้อที่ทดสอบ
3. **ข้อห้ามจากข้อความทั่วไปช่วยได้มาก** ใน MountainCar เกมยังชนะเท่าเดิม และข้อความทั่วไปกลับมาเกือบเหมือนเดิม
4. **โมเดลเลียนแบบครู จึงเก่งได้ไม่เกินครู**

5. **เกมยากขึ้นต้องมี feedback loop** LunarLander แก้ครั้งเดียวตกทุกเกม ต้องให้โมเดลขับเองแล้วครูเฉลยสถานะที่ไปเจอ (DAgger)

6. **neuron ประตูแก้ปัญหาที่ lm_head แก้ไม่ได้** lm_head เป็นเส้นตรงจึงต้องแลกเกมกับข้อความ ส่วน SiLU ใน MLP ทำ "เปิดเฉพาะข้อความเกม" ได้ จึงได้ทั้งสองอย่าง

7. **ครูเป็นเพดานของนักเรียน** เปลี่ยนครูจาก heuristic (43/50) เป็น GA (45/50) นักเรียนขึ้นจาก 35 เป็น 41 และไม่ตกเลย ส่วน RL จากคะแนนเกมอย่างเดียวไม่ช่วย (35 → 31)
8. **บอกชื่อค่าใน prompt ช่วยโมเดลอ่าน** `x=3 y=28 …` ดีกว่าตัวเลขเรียงกัน (25 → 35 จาก 50)

## MoE: สองเกมในโมเดลเดียว

แต่ละเกมมี neuron ของตัวเองใน layer 30 (expert) อยู่หลังประตูของตัวเอง (router): `neuron = SiLU(g_game·x) × (u·x)`
รายละเอียดและตัวเลขทั้งหมดอยู่ใน [README ภาษาอังกฤษ](../../README.md#mixture-of-experts-two-games-in-one-model) · วิดีโอ [`films/moe.mp4`](../../films/moe.mp4)

**ลองเองได้** (เปิดเป็นหน้าเว็บบนเครื่อง รันบน CPU ได้ ไม่ต้องมี GPU): `pip install torch transformers "gymnasium[box2d]" gradio` แล้ว `python moe/demo.py`
มี 3 แท็บ: **Play** ดูโมเดลเล่นสดพร้อมค่าประตู (เอา tag หรือ expert ออกแล้วจะเล่นไม่ได้), **Text** พิมพ์อะไรก็ได้แล้วเทียบโมเดลเดิมกับโมเดลที่แก้แล้ว, **Proof** ตรวจว่า weight เดิมทั้ง 272 ชุดไม่เปลี่ยนเลย

**expert อยู่ตรงไหน:** เป็นโมเดลเดียว ไม่ได้ซ้อนหลายโมเดล ใช้วิธีต่อ neuron ใหม่ท้าย MLP ของ layer 30 (layer สุดท้าย) ส่วนอื่นของโมเดลไม่เปลี่ยน

```
layer 30 MLP   down( SiLU(gate·x) × (up·x) )
  ของเดิม       1,536 neuron                          ไม่แตะ
  + ลูน่า           4 neuron มีประตู (แบบ combo เพิ่ม neuron สุ่ม 256)   ประตู g_lunar
  + CartPole        2 neuron มีประตู                                     ประตู g_cartpole
  = 1,542 neuron (แบบ combo 1,798)
```

- x คือ input ของ MLP ที่ token สุดท้าย ประตู g ของแต่ละเกมอ่าน tag ได้ราว +16 กับเกมของตัวเอง และติดลบมากกับอย่างอื่น
  prompt `[cartpole]` จึงเปิดเฉพาะ neuron ของ CartPole และข้อความทั่วไปไม่เปิดสักตัว
- แต่ละ neuron เขียนออกทาง down_proj ไปขยับเฉพาะ token ปุ่มของเกมตัวเอง (ลูน่า `0`–`3`, CartPole `0`/`1`) ผ่าน RMSNorm สุดท้ายและ lm_head
- layer 30 เป็น layer สุดท้าย ผลของ expert หนึ่งจึงไม่ไหลไปเป็น input ของอีกตัว ทั้งสองตัวรบกวนกันไม่ได้
- MountainCar ยังไม่มี expert แต่ router ของมันแยกได้แล้ว (margin +10.2) ถ้าจะเพิ่มก็ต่อเป็นก้อนที่สามแบบเดียวกัน
- การแก้ CartPole และ MountainCar รุ่นก่อน (แก้แถว lm_head ไม่มีประตู) เป็นการทดลองแยกต่างหาก ไม่ได้อยู่ในโมเดลนี้

- **Router:** บอกเกมด้วย tag ตายตัว `[lunar]` แยกได้ขาด (margin +8 ถึง +10, ข้อความทั่วไปเปิดประตู 0%) ส่วนประโยคอิสระยังหลุดราว 1 ใน 1,000
- **สอง expert อยู่ด้วยกัน:** ลูน่า 30/50 และ CartPole 50/50 เท่ากับตอนติดตั้งตัวเดียว ไม่มี tag = เล่นไม่ได้เหมือนโมเดลเดิม
- **SiLU รั่วตอนติดลบ:** ประตูที่ 8 ทำข้อความเปลี่ยน 0.62% ขยับเป็น 16 แล้วเหลือ 0%
- **ประตู + สูตรเกมอย่างเดียว:** neuron สุ่ม 256 ตัว (ใช้ bias จากทิศ c, อ่านเฉพาะ 16 ทิศหลักของเกม, กดด้วย β) ลูน่าลงจอด 40/50 (เดิม 41/50) แต่ข้อความทั่วไปคงเดิม 97.1% (เดิม 6.8%)

## ต่อไป

- MoE: หาว่าข้อความที่เปลี่ยน 2.9% มาจากตำแหน่งไหน รันหลาย seed และเพิ่ม MountainCar เป็น expert ตัวที่สาม
- หาตำแหน่งที่ควรแก้ด้วย gradient attribution หรือปิด neuron ทีละครึ่ง (group testing)

## เครดิต

- **อาจารย์ Chanwit Kaewkasi**: [Wisp](https://github.com/centillex-labs/wisp) ภาษาสำหรับ Weight Space Programming งานนี้ใช้วิธีแก้ weight แบบ closed-form และข้อห้ามแบบ `strawberry.wisp` ตามงานและการสอนของอาจารย์
- โมเดล [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) · เกม [Gymnasium](https://gymnasium.farama.org/)

> ไฟล์ในโฟลเดอร์ `docs/th/` เป็นสำเนาภาษาไทย ณ วันที่ 11 ธ.ค. 2026 (หน้ารวม: [index.html](index.html)) ฉบับหลักที่อัปเดตต่อคือภาษาอังกฤษ
