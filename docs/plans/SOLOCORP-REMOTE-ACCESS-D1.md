# SOLOCORP-REMOTE-ACCESS-D1 — เฟส ข: Remote Access via QR Pairing

> **สถานะ:** D1 (เอกสาร 1 หน้า) — ยังไม่ผ่าน = ห้ามเริ่ม Build จนกว่า CEO ตรวจเอกสารนี้
> **ที่มา:** Owner อนุมัติทิศ "ข้อ ข" (Remote Access) · ตรวจโค้ดจริง 2026-12-27 · เอกสารนี้ไม่แก้โค้ด ไม่ commit
> **ผู้ตรวจ D1:** CEO (≠ ผู้เขียน) · หลักฐาน: §2 อ้างไฟล์:บรรทัดที่ตรวจจริง
> **ต้นแบบ:** OpenCode Android App (Companion app, QR pairing, data stays on PC, no account)

## 1. วัตถุประสงค์เฟส ข

แอป SoloCorp ปัจจุบัน (`solocorp_app/`, server-rendered, `127.0.0.1:8766`) ใช้ได้เฉพาะบนเครื่อง host เท่านั้น
(เฟส ก เสร็จแล้ว — responsive + PWA ใช้งานได้บน loopback) เฟส ข ทำให้ **มือถือเป็น viewer + remote control**
ผ่าน QR pairing เหมือน WhatsApp Web โดย **ข้อมูลทั้งหมดยังอยู่บน PC** — มือถือไม่เก็บข้อมูลธุรกิจ

เส้นชัยเฟส ข: เสก QR บน PC → มือถือสแกน → paired ใน ≤3s → เปิดแอปบนมือถือเห็น Home/MCP/งาน/Settings
เหมือนเดสก์ท็อป 100% → ทำงานจากที่ไหนก็ได้ (LAN ก่อน, Internet ทีหลัง) → offline viewing ได้

### ทิศทางที่ล็อก (Owner อนุมัติ — ห้ามเปลี่ยนโดยไม่ผ่าน CEO)

| # | ทิศทาง | รายละเอียด |
|:-:|:--|:--|
| 1 | **ข้อมูลอยู่บน PC 100%** | ไม่ sync ข้อมูลธุรกิจไปมือถือ; มือถือเป็น viewer + remote control เท่านั้น |
| 2 | **QR pairing** | เหมือน WhatsApp Web — PC สร้าง QR, มือถือสแกน, pairing token หมดอายุ |
| 3 | **LAN ก่อน Internet** | Phase 1: LAN (same network) → Phase 2: Internet (tunnel/relay) → Phase 3: Cloud option |
| 4 | **Native App ยังไม่ทำ** | ใช้ PWA+Responsive เดิมเป็นฐาน (เฟส ก) — ไม่ native Android/iOS |
| 5 | **Single-User ก่อน Multi-User** | เจ้าของคนเดียวคู่กับ PC 1 เครื่องก่อน; multi-user เป็น deferred |
| 6 | **PWA ก่อน Native** | ใช้ browser-based PWA ที่ pairing แล้ว — ไม่พัฒนา native app |

## 2. OpenCode เป็นต้นแบบ — จุดเด่น + จุดอ่อน

| ด้าน | OpenCode Android | SoloCorp (เป้า) | ตัดสิน |
|:--|:--|:--|:--|
| ** pairing** | QR scan → paired ≤2s, data stays on PC | QR scan → paired ≤3s (LAN), ≤5s (Internet) | นำมาใช้ |
| **Data location** | ข้อมูลอยู่บน PC 100%, มือถือเป็น companion | เหมือน — ข้อมูลอยู่บน PC, มือถือ viewer+remote | นำมาใช้ |
| **Account** | ไม่ต้องสร้าง account | ไม่ต้องสร้าง account — pairing token เท่านั้น | นำมาใช้ |
| **UI** | Native Material UI, 100K+ downloads, 4.8 rating | PWA+Responsive (เฟส ก) — ไม่ native แต่ feature parity 100% | นำมาใช้ (adaptive) |
| **Reconnection** | หลุดแล้วต้องสแกน QR ใหม่บ่อย | **auto-retry + exponential backoff + session resume** (ทำได้ดีกว่า) | ปรับปรุง |
| **File Transfer** | ฝั่งเดียว (PC→mobile เท่านั้น) | **สองทาง** (mobile↔PC, drag-drop, progress bar) | ปรับปรุง |
| **Push Notification** | ไม่มี | **Web Push (VAPID) + in-app notification** | ปรับปรุง |
| **Offline Viewing** | ไม่มี (ต้อง online) | **cached read-only + offline banner** | ปรับปรุง |
| **Multi-Server** | 1 server ต่อ 1 app instance | **switch between paired servers (PC+Cloud)** | ปรับปรุง |
| **Cloud Option** | ไม่มี (local only) | **optional cloud relay (Phase 3)** | ปรับปรุง |
| **Onboarding** | ไม่มี interactive guide | **step-by-step wizard + "pair your first device"** | ปรับปรุง |

**จุดเด่น OpenCode ที่นำมาใช้ (6 ข้อ):** QR pairing · data stays on PC · no account · native companion feel · 100K+ proven UX · 4.8 rating quality bar

**จุดอ่อน OpenCode ที่ SoloCorp ทำได้ดีกว่า (7 ข้อ):** Reconnection robustness · File Transfer สองทาง · Push Notification · Offline Viewing · Multi-Server · Cloud Option · Interactive Onboarding

## 3. ขอบเขต

**ทำ (เฟส ข):**
- QR pairing (PC สร้าง QR, มือถือสแกน, pairing token)
- Auth token (session-based, expiry, revoke)
- Network exposure (bind LAN IP, port config, firewall guide)
- HTTPS (self-signed cert + trust flow สำหรับ LAN)
- Device management (list/revoke paired devices)
- File upload (mobile→PC, drag-drop, progress)
- Responsive UI (mobile-first, feature parity 100%)
- Auto-reconnect + session resume
- Offline viewing (cached read-only)
- Web Push notification (VAPID)
- Interactive onboarding wizard

**ไม่ทำ (เด็ดขาดในเฟสนี้):**
- Native Android/iOS app (ใช้ PWA)
- Multi-user (single-owner ก่อน)
- Cloud hosting (Phase 3 — deferred)
- Internet tunnel/relay (Phase 2 — deferred)
- Real-time collaboration (single-user)
- Video/voice call
- Payment/billing integration

## 4. สถาปัตยกรรม

```
┌─────────────────────────────────────────────────────────────────────┐
│                        MOBILE (PWA)                                 │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐   │
│  │  Home/MCP  │  │   Tasks    │  │  Settings  │  │  Offline   │   │
│  │  (viewer)  │  │ (remote)   │  │ (device)   │  │  (cache)   │   │
│  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘   │
│        └───────────────┼───────────────┼───────────────┘           │
│                        ▼                                               │
│              ┌─────────────────────┐                                  │
│              │  CONNECTION MANAGER │  (auto-retry, backoff, resume)   │
│              │  (PWA + SW cache)   │                                  │
│              └──────────┬──────────┘                                  │
└─────────────────────────┼─────────────────────────────────────────────┘
                          │  HTTPS (LAN → Internet → Cloud)
                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    SOLOCORP SERVER (PC / Cloud)                     │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐   │
│  │  QR Pair   │  │   Auth     │  │  Device    │  │   File     │   │
│  │  Generator │  │  (token)   │  │  Manager   │  │  Transfer  │   │
│  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘   │
│        └───────────────┼───────────────┼───────────────┘           │
│                        ▼                                               │
│              ┌─────────────────────┐                                  │
│              │   SOLOCORP APP      │  (FastAPI, 127.0.0.1:8766)      │
│              │   (data layer)      │  (Central Bus, MCPs, workers)    │
│              └─────────────────────┘                                  │
└─────────────────────────────────────────────────────────────────────┘
```

**Flow:** Mobile PWA ↔ Connection Manager (auto-retry/backoff/resume) ↔ SoloCorp Server (PC/Cloud) ↔ SoloCorp App (data layer)

## 5. งานที่ต้องสร้าง (เรียงลำดับความสำคัญ + ความยาก)

| ลำดับ | งาน | ความสำคัญ | ความยาก | ผู้รับผิดชอบเสนอ |
|:--:|:--|:--:|:--:|:--|
| 1 | **Auth (B1)** | สูงสุด | กลาง | Backend Architect + Security |
| 2 | **Pairing (B2)** | สูงสุด | กลาง | Frontend + Backend |
| 3 | **Network Exposure (B3)** | สูง | กลาง | NetEng + Security |
| 4 | **HTTPS (B4)** | สูง | กลาง | NetEng + Backend |
| 5 | **Device Management (B5)** | กลาง | ต่ำ | Frontend + Backend |
| 6 | **File Upload (B6)** | กลาง | กลาง | Frontend + Backend |
| 7 | **Responsive UI (B7)** | กลาง | ต่ำ | UI Designer + Frontend |

**ข้อเสนอเริ่มก่อน:** B1-Auth (token infra) → B2-Pairing (QR flow) → B3-Network (LAN bind) → B4-HTTPS (cert) → B5/B6/B7 ขนานกัน

## 6. Acceptance Criteria (วัดได้ — ผู้ตรวจ ≠ ผู้ทำ)

1. **QR scan → paired ≤3s** (LAN): สแกน QR บน PC → มือถือ paired และเห็น Home ใน ≤3s
2. **Auto-reconnect:** หลุด WiFi → กลับมา → auto-retry + resume session โดยไม่ต้องสแกน QR ใหม่
3. **File upload สองทาง:** mobile→PC upload ไฟล์ ≤50MB, progress bar, PC→mobile download
4. **Offline viewing:** ปิด server → มือถือเห็น cached read-only + banner "offline" ไม่ crash
5. **Feature parity 100%:** ทุกหน้า Home/MCP/งาน/Settings ใช้งานได้บนมือถือเหมือนเดสก์ท็อป
6. **Device management:** list paired devices, revoke device, revoke all
7. **Push notification:** Web Push (VAPID) แจ้งเตือนเมื่อมีงานใหม่/error
8. **Security:** HTTPS only (LAN), token expiry ≤24h, revoke on logout, no data leak on mobile storage
9. **Onboarding:** first-time user ทำ pairing ได้ภายใน 2 นาทีโดยไม่ต้องอ่าน docs

## 7. ความเสี่ยงและมาตรการ

| ความเสี่ยง | มาตรการใน Build |
|:--|:--|
| **Network exposure** (เปิด bind นอก loopback) | bind เฉพาะ LAN IP ที่เลือก; firewall guide; HTTPS mandatory; token required |
| **Token leak** (QR ถูกถ่ายรูป) | pairing token หมดอายุ ≤60s; session token expiry ≤24h; revoke ได้ทันที |
| **Data leak on mobile** (cache เก็บข้อมูล) | cache เฉพาะ shell/asset; ข้อมูลธุรกิจไม่ cache บน mobile; SW scope จำกัด |
| **MITM on LAN** | HTTPS self-signed + trust flow; certificate pinning (optional) |
| **Device theft** | revoke device จาก PC; session invalidate ทันที |
| **Cloud relay security** (Phase 3) | end-to-end encryption; zero-knowledge relay; deferred to Phase 3 |

## 8. แผนเทสต์

| ขั้น | สภาพแวดล้อม | ทดสอบ | เกณฑ์ผ่าน |
|:--:|:--|:--|:--|
| **Phase 1** | LAN (same WiFi) | QR pairing, auto-reconnect, file transfer, offline viewing | paired ≤3s, reconnect ≤5s, upload ≤10s |
| **Phase 2** | Internet (tunnel/relay) | pairing ผ่าน Internet, reconnect across networks | paired ≤5s, reconnect ≤10s |
| **Phase 3** | Cloud relay (optional) | cloud pairing, multi-server switch | paired ≤5s, switch ≤2s |

## 9. แตกงานให้ specialist สำหรับเฟส Build

| รหัส | งาน | ผู้รับผิดชอบเสนอ | ขึ้นกับ |
|:--|:--|:--|:--|
| **B1-Auth** | token infra: generate/verify/revoke/expiry, session store | `backend-architect` + `security-engineer` | — เริ่มก่อน |
| **B2-Pairing** | QR generator (PC), QR scanner (mobile), pairing flow, token exchange | `frontend-developer` + `backend-architect` | B1-Auth |
| **B3-Network** | bind LAN IP, port config, firewall guide, network discovery | `neteng-neet` + `security-engineer` | B1-Auth |
| **B4-HTTPS** | self-signed cert generation, trust flow, cert renewal | `neteng-neet` + `backend-architect` | B3-Network |
| **B5-Device** | device list, revoke, device fingerprint, session per device | `frontend-developer` + `backend-architect` | B1-Auth, B2-Pairing |
| **B6-Upload** | file upload (mobile→PC), download (PC→mobile), progress, chunking | `frontend-developer` + `backend-architect` | B1-Auth, B2-Pairing |
| **B7-UI** | responsive mobile-first, feature parity, onboarding wizard, offline banner | `ui-designer` + `frontend-developer` | B2-Pairing |

**ข้อเสนอเริ่มก่อน:** B1-Auth (token infra) → B2-Pairing + B3-Network ขนานกัน → B4-HTTPS → B5/B6/B7 ขนานกัน

## 10. คำตัดสิน CEO เรื่อง scope

> **คำตัดสิน CEO (2026-12-27):**
> 1. **LAN ก่อน Internet** — Phase 1 ทำ LAN only; Internet tunnel เป็น Phase 2 (deferred)
> 2. **PWA ก่อน Native** — ใช้ PWA+Responsive เดิม (เฟส ก) เป็นฐาน; ไม่ทำ native app
> 3. **Single-User ก่อน Multi-User** — เจ้าของคนเดียวคู่กับ PC 1 เครื่อง; multi-user เป็น deferred
> 4. **ข้อมูลอยู่บน PC 100%** — มือถือเป็น viewer+remote control เท่านั้น; ไม่ sync ข้อมูลธุรกิจ
> 5. **QR pairing เหมือน WhatsApp Web** — PC สร้าง QR, มือถือสแกน, pairing token หมดอายุ
> 6. **Feature parity 100%** — ทุกหน้าที่เดสก์ท็อปมี มือถือต้องมีเหมือนกัน
> 7. **ซ่อนความซับซ้อน** — UX ต้องใช้งานง่าย ไม่ต้องอ่าน docs มาก

## 11. หมายเหตุรอบ D1 นี้

ตรวจ `git status` ก่อนเขียน: branch `work/phase5-baseline-v2`, working tree dirty อยู่ก่อน
(แก้ 12 ไฟล์ + untracked จำนวนมากรวม `solocorp_app/src/`) —
**รอบนี้แตะเฉพาะไฟล์เอกสารนี้ ไม่แก้โค้ดแอป ไม่ commit** · Build ควรเริ่มบน branch สะอาดที่ CEO กำหนด

**ห้ามแตะ:** `solocorp_app/src/` (ของ GINVA) — ไม่แก้ไขในรอบนี้