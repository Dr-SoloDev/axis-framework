# RECORD-MANUAL — screen recording ของ Rung 1 (E6)

> เป้าหมาย: วิดีโอ **60–90 วินาที** ที่แสดงคนนอกติดตั้ง/สั่งงาน/ได้ไฟล์จริง
> และพิสูจน์ว่าไฟล์ตรวจซ้ำได้ — ใช้เป็นหลักฐาน E6 คู่กับ evidence bundle

## สิ่งที่ต้องมีก่อนอัด

```bash
# ติดตั้ง (ครั้งเดียว)
pipx install /path/to/Lab-solocorp-os2.4
solocorp                     # → http://127.0.0.1:8766
```

- ตั้ง provider ของคุณที่ `http://127.0.0.1:8766/settings` (key จะถูก mask)
- เตรียม terminal หนึ่งหน้าต่าง (ตัวอักษรใหญ่พออ่านออก)
- เริ่มอัด: OBS Studio / `ffmpeg -f x11grab` / macOS `Cmd+Shift+5` / Windows `Win+G`
  - แนะนำ 1280×720 หรือ 1920×1080, 30fps

## ลำดับ 60–90 วินาที (ตรงกับที่ระบบทำจริง)

| เวลา | ทำอะไร | ต้องเห็นอะไรในวิดีโอ |
|:--|:--|:--|
| 0–10s | เปิด `http://127.0.0.1:8766` | Home แสดงสถานะแอป + modules 12 ตัว |
| 10–20s | ไป `/settings` | provider = `configured`, Credential = `…ตัวท้าย` (ไม่ใช่ key เต็ม) |
| 20–35s | ไป `/chat` พิมพ์ brief เช่น "เขียนโพสต์ LinkedIn เรื่อง Rung 1 สำหรับเจ้าของธุรกิจขนาดเล็ก" | บรรทัด **ประมาณการ: ≈ $0.000482 (in ~16 / out ~800 tokens) · openai/gpt-4o-mini** ขึ้นก่อนกดส่ง |
| 35–50s | กด **Send to CEO loop** | task `completed` · **Artifact: path จริง + sha256** · Model reply (ถ้าตั้ง provider) |
| 50–65s | ใน terminal: `solocorp evidence --task <task_id> --out ./evidence-demo` แล้ว `cd evidence-demo && bash verify.sh; echo $?` | ไฟล์ 6 อย่างใน bundle · `verify.sh` พิมพ์ `OK` · `echo $?` = **0** |
| 65–80s | แก้ artifact 1 ไบต์: `printf X >> artifact/<file>` แล้ว `bash verify.sh; echo $?` | `FAILED` + exit **1** (พิสูจน์ว่า verify จริง) |

> ห้ามตัดต่อให้ดูเหมือนสำเร็จ — อัดครั้งเดียวต่อเนื่อง ถ้าพลาดให้เริ่มใหม่

## Automated recording ที่ใช้ในรอบนี้ (ไม่ใช่ของปลอม)

`bus/evidence/2026-12-02/rung1-e7-e6/screen-recording.mp4` ถูกอัดจาก **UI จริง**
ของแอปที่รันอยู่ (server-rendered, provider stub ที่เรียกผ่าน HTTP จริง 1 ครั้ง):

1. `google-chrome --headless=new --remote-debugging-port=9333`
2. `drive-recording.mjs` (ใน evidence dir) เดินหน้า Home → Settings → Chat →
   พิมพ์ brief → รอ estimate → กด Send → Task History แล้วเก็บภาพผ่าน CDP
   ทุก ~0.6 วินาที (95 เฟรม)
3. `ffmpeg -framerate 1.6 -i frame_%04d.png -c:v libx264 -pix_fmt yuv420p screen-recording.mp4`
   → 59.4 วินาที 1280×800

ข้อจำกัด: เป็น headless browser capture (ไม่เห็น desktop/ตัว cursor) และใช้ stub
provider ในเครื่องเพื่อไม่ให้มีค่าใช้จ่าย/ไม่ส่ง key ออกเน็ตเวิร์ก —
สำหรับ E6 ของจริงกับ provider เจ้าของ ให้อัดตามตารางด้านบนแทน
