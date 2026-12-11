# CartPole ด้วย Weight-Space Programming

[English](README.md) · **ภาษาไทย**

ให้ LLM ขนาดเล็ก (SmolLM2-135M-Instruct) เล่น CartPole โดย**ไม่เทรน** แก้แค่ 2 แถวของ `lm_head` (token `"0"` กับ `"1"`) ด้วยสูตร closed-form

แนวคิดอ้างอิง: [Sparks of Weight-Space Programming](https://rikiyat.github.io/blog/weight-space-programming/) และ [wisp](https://github.com/centillex-labs/wisp)

## วิธีรัน

```bash
cd cartpole
python cartpole_wsp.py --selftest   # เช็กสภาพแวดล้อมด้วยโมเดลสุ่มขนาดเล็ก (ไม่กี่วินาที)
python cartpole_wsp.py              # ของจริง: ก่อนแก้ → แก้ → หลังแก้
python ask.py --edit                # พิมพ์ถามโมเดล (ตัวเดิมไม่ต้องใส่ --edit)
```

## วิธีการ

```
ครู (K·q > 0) เล่นเกม → 3,000 สถานะ + เฉลย ±1
        ▼
โมเดลเดิมอ่าน "0 3 2 10:" → h (576 ค่า หลัง layer 30 + final norm)
        ▼
ridge regression หา a (576), b  ให้  a·h + b ≈ เฉลย      (2,400 fit / 600 held-out)
        ▼
แถว "1" += a·gain/2,  แถว "0" −= a·gain/2,  bias ±gain·b/2 + lift
        ▼
logit("1") − logit("0") = (W₁−W₀)·h + gain·(a·h + b)  → > 0 ดันขวา
```

- **ครู:** `0.1x + 0.5v + 5θ + 1ω > 0` เป็น linear controller ที่เขียนเอง เล่นได้ 500/500
- **เกณฑ์ 0:** จุดกึ่งกลางของเฉลย ±1 (ใช้เฉลย 0/2 กับเกณฑ์ 1 ก็ได้ผลเหมือนกันทุกข้อ)
- **gain 6:** สูตรครูต้องชนะความเห็นเดิม `(W₁−W₀)·h` จากข้อมูลคำนวณได้ว่าต้องใช้ ≈4.1 จึงจะชนะ 99%
- **lift:** ยก "0"/"1" ให้ชนะ token อื่นทั้ง 49,150 ตัว

## ผล (Apple Silicon, MPS)

| | ก่อนแก้ | หลังแก้ |
|---|---|---|
| step เฉลี่ย (5 episode, เต็ม 500) | 27.6 | **500** |
| คำตอบอันดับหนึ่งไม่ใช่ "0"/"1" | 65% | 0% |
| probe `a·h+b` ตรงกับครู (held-out) | | 99.2% |
| โมเดลที่แก้แล้วตรงกับครู (held-out, รวม `(W₁−W₀)·h`) | 48.7% | 98.7% |

ความเร็ว: ตัดสินใจ 1 step ใช้ 11.9 ms บน MPS (84 step/s) และ 42 ms บน CPU ตัว ridge ใช้ 0.01 วินาที

## ข้อจำกัดที่พบ

**การแก้ 2 แถวกระทบทุกข้อความ ไม่ใช่แค่ตอนเล่นเกม** (`experiments/side_effects.py`)

| ข้อความ | โมเดลเดิม | แก้แล้ว (มี lift) | แก้แล้ว (ไม่มี lift) |
|---|---|---|---|
| `The capital of Thailand is` | ` Bang` | `0` | `0` |
| `1 + 1 =` | ` ` | `1` | `1` |
| `def add(a, b): return` | ` a` | `1` | `1` |

สาเหตุ: a ถูก fit จาก h ของข้อความแบบ `"0 3 2 10:"` เท่านั้น h ของข้อความอื่นต่างไปมาก `a·h` จึงออกมาใหญ่มาก ทางแก้ที่เป็นไปได้
1. เก็บ a, b ไว้นอกโมเดล (probe) ไม่แตะ weight
2. เก็บเป็น patch แยก (2×576 + 2 ค่า) แล้วสลับใช้
3. ใส่ h ของข้อความทั่วไปเป็นข้อห้ามตอน fit (เป้า `a·h + b ≈ 0`) แบบ control prompt ใน `strawberry.wisp`

ข้อสังเกตอื่น
- โมเดลเลียนแบบครู จึงเก่งได้ไม่เกินครู
- wisp `with_head` ห้ามแก้ bias ถ้าจะทำใน wisp ต้องใส่ผลของ lift ไว้ในแถวแทน

**ทางที่ 3 ทดลองแล้วใน [MountainCar](../mountaincar/README.th.md):** ข้อความทั่วไปยังตอบเหมือนเดิม 93.7% (ไม่มีข้อห้ามได้ 41.4%)

## โครงสร้าง

```
cartpole_wsp.py                 สคริปต์หลัก
ask.py                          ถามโมเดล (สถานะเกม หรือข้อความอะไรก็ได้)
cartpole_replay.html            ภาพเคลื่อนไหวเทียบก่อนกับหลังแก้ (episode seed 1000: 44 → 500 step)
motion/                         source ของแอนิเมชันอธิบาย (ดู motion/README.th.md)
experiments/                    รันจากโฟลเดอร์ cartpole/ เช่น python experiments/gain.py
  common.py                     โหลดโมเดล, เก็บ 3,000 สถานะ, H
  teacher_baselines.py          ครู vs ดูแค่มุมเสา vs สุ่ม vs ดันขวาตลอด
  threshold.py                  ทำไมเกณฑ์ 0
  gain.py                       gain ต้องใช้เท่าไร
  side_effects.py               ผลกระทบต่อข้อความทั่วไป
  record_replay.py              สร้าง cartpole_replay.html ใหม่
```
