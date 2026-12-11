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

## MoE ตามเกม (เริ่มทดลอง)

แนวคิด: แต่ละเกมมีกลุ่ม neuron ของตัวเอง (expert) และ router ที่ดูจาก prompt ว่าเป็นเกมอะไร
`moe/router_probe.py` หาทิศ router ของแต่ละเกมด้วย ridge แล้ววัดว่าแยกได้ไหมบนประโยคที่ไม่เคยเห็น

```
python moe/router_probe.py --gen 2000 --kv 1000   # เพิ่มข้อความทั่วไป 2000 + key=value 1000 เป็นตัวอย่างลบ
```

ผลล่าสุด (layer 30): เกมแยกจากกันได้ชัดเสมอ (ห่าง 7–14) แต่แยกจากข้อความทั่วไปยังไม่พอ:
ลูน่า margin +4.58, CartPole +0.49, MountainCar −2.30 (โดนข้อความเรื่องกฎรหัสผ่านหลอก)

## ต่อไป

- MoE: router ต้องแยกจากข้อความทั่วไปให้ได้ก่อน แล้วสร้าง expert CartPole ให้อยู่ร่วมกับลูน่า
- LunarLander: รวมการรักษาข้อความทั่วไป (แบบประตู) เข้ากับสูตรเกมอย่างเดียว
- หาตำแหน่งที่ควรแก้ด้วย gradient attribution หรือปิด neuron ทีละครึ่ง (group testing)

## เครดิต

- **อาจารย์ Chanwit Kaewkasi**: [Wisp](https://github.com/centillex-labs/wisp) ภาษาสำหรับ Weight Space Programming งานนี้ใช้วิธีแก้ weight แบบ closed-form และข้อห้ามแบบ `strawberry.wisp` ตามงานและการสอนของอาจารย์
- โมเดล [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) · เกม [Gymnasium](https://gymnasium.farama.org/)

> ไฟล์ในโฟลเดอร์ `docs/th/` เป็นสำเนาภาษาไทย ณ วันที่ 11 ธ.ค. 2026 (หน้ารวม: [index.html](index.html)) ฉบับหลักที่อัปเดตต่อคือภาษาอังกฤษ
