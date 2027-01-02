# Hardware Health Check — 2027-01-02

**เครื่อง:** Acer TravelMate P643-M (laptop) · Ubuntu 24.04.5 · i7-3632QM · 15 GiB RAM · Intel HD 4000
**ผู้ตรวจ:** CEO (probes) + Owner (SMART ด้วย sudo) · **ครั้งถัดไป:** เทียบค่ากับไฟล์นี้

## ผลรวม: 🟢 ปกติทั้งระบบ (มี 2 จุดเฝ้าระวัง)

## SMART

### SSD /dev/sda — HS-SSD-E100 256G → **PASSED** 🟢
| ค่า | อ่านได้ |
|:--|:--|
| Power-On Hours | 2,907 ชม. (~121 วัน) |
| Power Cycles | 354 |
| Reallocated / Pending / CRC errors | **0 / 0 / 0** ✅ |
| อุณหภูมิ | 48°C (min 21 · **max 78** ตอนหนัก) |

### HDD /dev/sdb — HGST HTS541010A9E680 1TB → **PASSED** 🟡 (เฝ้า Load_Cycle)
| ค่า | อ่านได้ |
|:--|:--|
| Power-On Hours | **9,077 ชม. (~1.04 ปี)** |
| Start/Stop count | 3,529 |
| **Load_Cycle_Count** | **133,615** (VALUE 87) ⚠️ สูง — head park บ่อย |
| Reallocated / Pending / Offline_Uncorr | **0 / 0 / 0** ✅ ผิวดี |
| อุณหภูมิ | 30°C (min 19 · max 59) 🟢 |

## ปัญหาวันนี้ที่แก้แล้ว
- **ไฟตก → HDD 1TB หลุด mount → /data หายเงียบๆ** (`nofail` ใน fstab) · mount คืนแล้วด้วย `udisksctl` · watchdog 5 นาทีติดตั้งแล้ว (`~/.opencode/bin/check-data-mount.sh` + cron) · git history ครบ ไม่สูญหาย

## จุดเฝ้าระวัง / งานถัดไป
1. **HDD**: Load_Cycle สูง + อายุ 1 ปีใช้งาน → สำรอง /data (76G) ไป USB DATA-BACKUP ด้วย `usb-backup sync`
2. **SSD root 70%** (154G/234G) → อย่าให้เกิน ~85%
3. **อุณหภูมิ SSD peak 78°C** → ระบายอากาศใต้เครื่อง / เลี่ยงงาน heavy ยาวๆ
4. ถ้าต้องการลด head parking ของ HDD: ตั้ง APM (ต้อง root) หรือปล่อยตามธรรมชาติเพราะเป็น HDD ลูกโน้ตบุ๊ก

## ค่าที่ไม่ต้องกังวล
- ACPI `AE_TYPE BufferField` / `_OSC AE_ERROR` = เฟิร์มแวร์ Acer รุ่นเก่า ไม่ใช่ฮาร์ดแวร์เสีย
- USB `string descriptor read error -22` ที่พอร์ต 1-1.4 = อุปกรณ์ generic บน hub
- GPU เป็น Intel HD 4000 → Android emulator ต้อง `-gpu guest` (host GPU ให้จอดำ)
