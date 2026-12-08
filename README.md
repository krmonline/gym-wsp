# gym-wsp: ให้ LLM เล่นเกม Gymnasium ด้วย Weight-Space Programming

ให้ LLM ขนาดเล็ก (SmolLM2-135M-Instruct) เล่นเกมใน [Gymnasium](https://gymnasium.farama.org/) โดย**ไม่เทรน** แก้แค่ไม่กี่แถวของ `lm_head` ด้วยสูตร closed-form (ridge regression บน hidden state สุดท้าย) ให้โมเดลเลียนแบบ "ครู" ที่เป็นสูตรควบคุมเขียนเอง

แนวคิดอ้างอิง: [Sparks of Weight-Space Programming](https://rikiyat.github.io/blog/weight-space-programming/) และ [wisp](https://github.com/centillex-labs/wisp)

## เกมที่ทำแล้ว

| เกม | action | แก้ lm_head | ก่อนแก้ | หลังแก้ | ข้อความทั่วไปยังเหมือนเดิม | รายละเอียด |
|---|---|---|---|---|---|---|
| CartPole-v1 | 2 | 2 แถว + bias | 27.6 step | **500/500** | ❌ เสียทุกข้อที่ทดสอบ | [cartpole/](cartpole/README.md) |
| MountainCar-v0 | 3 | 3 แถว + bias | ถึงธง 0/10 | **ถึงธง 10/10** | ✓ 93.7% (มีข้อห้าม) | [mountaincar/](mountaincar/README.md) |
| LunarLander-v3 | 4 | 4 แถว + bias, DAgger 8 รอบ | ลงจอด 0/20 | **ลงจอด 11/20** (ไม่มีข้อห้าม) | ❌ 3.6% · มีข้อห้าม 5/20 กับ 77.8% | [lunarlander/](lunarlander/README.md) |

ภาพเคลื่อนไหวเทียบก่อนกับหลังแก้: `cartpole/cartpole_replay.html`, `mountaincar/mountaincar_replay.html` และ `lunarlander/lunarlander_replay.html` (เปิดในเบราว์เซอร์ได้เลย)

แอนิเมชันอธิบายขั้นตอน (Motion): `cartpole/motion/` และ `mountaincar/motion/` (source พร้อมลิงก์ดูใน README ของแต่ละโฟลเดอร์)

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

## ต่อไป

LunarLander: ใส่ neuron "ประตู" ใน MLP layer สุดท้าย ให้ส่วนที่แก้ทำงานเฉพาะข้อความเกม เพื่อให้ได้ทั้งเกมและข้อความทั่วไป
