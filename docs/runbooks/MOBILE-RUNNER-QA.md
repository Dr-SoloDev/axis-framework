# Mobile Runner MCP (QA) — Runbook

> **วัตถุประสงค์:** ให้คน/agent อีกคน boot Android emulator จาก install ถาวร, attach ผ่าน MCP
> `mobile-runner`, เก็บ snapshot/screenshot เป็นหลักฐาน QA ได้ซ้ำ และปิดเครื่องสะอาด
> **สถานะ (2027-01-01):** install ถาวรที่ `~/.opencode/mobile-runner/` — relocation proof ผ่าน 6/6
> (`initialize`, `attach_android`, `snapshot(settings)`, `screenshot(mcp)`, `stop`, `cleanup`)
> **ขอบเขต:** Android emulator บน Linux x64 เท่านั้น · iOS ยังไม่พิสูจน์บนเครื่องนี้
> **หลักฐานอ้างอิง:** `bus/evidence/mobile-runner-spike-20270101/relocation/` (transcript + snapshot + screenshot + verdicts)

## 1. Purpose + scope

Mobile Runner (QA) เป็น MCP server ที่ให้ QA agent ควบคุม Android emulator: boot/attach,
snapshot element tree, screenshot, tap/text, stop session

| ทำได้ (พิสูจน์แล้ว) | ยังไม่พิสูจน์ / ข้อจำกัด |
|:--|:--|
| boot AVD `MobileRunner` ด้วย `-gpu guest -no-window` | iOS simulator (`x86sim`) บนเครื่องนี้ |
| `attach_android` + `snapshot` + `screenshot` + `stop` ผ่าน MCP | `start_android` ด้วย `gpu=guest` (facade ปฏิเสธ) |
| snapshot คืน element จริงของ Settings (40 elements, 22 เป็นของ `com.android.settings`) | UI assertion ที่รวดเร็ว — `-gpu guest` ช้า |
| screenshot มีหลายสีจริง (922 unique colors, 1080×1920) | ANR dialog ของ SystemUI บน guest renderer |

**ไม่ทำ:** ไม่รันบน Windows/macOS ในเครื่องนี้ · ไม่ใช้ sudo · ไม่แตะ repo ระหว่าง run

## 2. Install layout (permanent, 2027-01-01)

ติดตั้งใต้ `~/.opencode/mobile-runner/` (อยู่ใต้ `~/.opencode/**` ที่อนุญาตแล้ว):

| Path | อะไร | ขนาด |
|:--|:--|--:|
| `~/.opencode/mobile-runner/dist/mobile-runner-0.2.0/linux-x64/mobile-runner` | MCP binary (0.2.0, glibc ≥ 2.28) | 16M |
| `~/.opencode/mobile-runner/jdk/` | JDK 17 portable (Temurin 17.0.21.1) | 319M |
| `~/.opencode/mobile-runner/android-sdk/` | Android SDK: `platform-tools` (adb 37.0.3), `emulator` 37.3.10.0, `system-images/android-35/google_apis/x86_64`, `cmdline-tools`, `licenses` | 4.6G |
| `~/.opencode/mobile-runner/avd/` | AVD `MobileRunner` (android-35, x86_64, pixel_10) — ตัวจริง | 1.4G |

รวม ~6.3G · AVD ini ถูกแก้ `path=` ให้ชี้ path ใหม่แล้ว (`avd/MobileRunner.ini`)
`config.ini` ใช้ `image.sysdir.1=system-images/...` แบบ relative จึง resolve ตาม `ANDROID_HOME` ใหม่เอง

## 3. Environment (คัดลอกได้)

```bash
export MR_ROOT="$HOME/.opencode/mobile-runner"
export JAVA_HOME="$MR_ROOT/jdk"
export ANDROID_HOME="$MR_ROOT/android-sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"        # จำเป็นเฉพาะ tool เก่าบางตัว
export ANDROID_AVD_HOME="$MR_ROOT/avd"         # ต้องตั้ง ไม่งั้น emulator จะไปเจอ stub ที่ ~/.android/avd
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
```

`opencode.jsonc` → `mcp.servers.mobile-runner` ตั้ง environment ชุดเดียวกันนี้ให้ MCP อยู่แล้ว

## 4. Prerequisites

| สิ่ง | เกณฑ์ | ตรวจด้วย |
|:--|:--|:--|
| KVM | `/dev/kvm` เข้าถึงได้ (user อยู่ใน group `kvm`) | `ls -l /dev/kvm` |
| CPU/RAM | x86_64 + KVM (boot ไม่ได้ถ้าไม่มี KVM) | `emulator -accel-check` |
| JDK | 17+ (ใช้ portable ใน `jdk/` ก็พอ) | `"$JAVA_HOME/bin/java" -version` |
| SDK | platform-tools + emulator + system image android-35 | `"$ANDROID_HOME/emulator/emulator" -version` |
| Disk | ≥ 8G ว่าง (install 6.3G + userdata ที่โตขึ้น) | `df -h ~/.opencode` |
| Display | ไม่ต้องใช้จอ — ใช้ `-no-window` | — |

ห้าม sudo: ทุกอย่างอยู่ใน home ของผู้ใช้

## 5. Boot + attach (คำสั่งที่ผ่านจริง)

### 5.1 Boot emulator (แยก process, ไม่ผ่าน MCP)

`start_android` ของ MCP **ไม่รับ** `gpu=guest` (`unsupported Android GPU mode`) แต่ `-gpu guest`
คือ config เดียวที่ render ได้จริงบน host นี้ (Intel HD 4000 + Mesa) → ต้อง boot เองแล้ว attach

```bash
"$ANDROID_HOME/emulator/emulator" -avd MobileRunner \
  -no-snapshot -no-boot-anim -gpu guest -no-window -no-audio \
  > /tmp/mobile-runner-boot.log 2>&1 &
adb wait-for-device

# boot เสร็จจริง (~40–60s)
until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = "1" ]; do sleep 3; done

# กัน ANR dialog ของ SystemUI (ข้อจำกัดของ guest renderer)
adb shell settings put global hide_error_dialogs 1
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
```

### 5.2 รอ launcher settle แล้วเปิด Settings

หลัง `boot_completed` ยังมี FallbackHome → launcher transition อีก ~15s ซึ่งจะแย่ง focus
ถ้า `am start` เร็วเกินไป Settings จะถูกทับ ต้องรอ launcher ก่อน:

```bash
until adb shell dumpsys window | grep -q 'mCurrentFocus=.*nexuslauncher'; do sleep 3; done
adb shell am start -W -n com.android.settings/.Settings
until adb shell dumpsys window | grep -q 'mCurrentFocus=.*com.android.settings'; do sleep 3; done
```

### 5.2.1 ทางลัด: รัน proof script ที่เก็บหลักฐานครบ

`bus/evidence/mobile-runner-spike-20270101/relocation/proof-relocated.py` ทำ 5.1–5.4 ทั้งหมด
(boot → settle → Settings → MCP attach → snapshot → screenshot → stop → cleanup) แล้วเขียน
`proof.log`, `mcp-transcript.jsonl`, `snapshot-settings.json`, `mcp-screenshot-0.png`,
`adb-screencap.png`, `color-counts.log`, `verdicts.json` ลงโฟลเดอร์เดียวกัน

### 5.3 MCP attach (จาก QA session ที่มี server `mobile-runner`)

ใน OpenCode session ที่โหลด `opencode.jsonc` แล้ว เรียก tools ตามลำดับ:

```
attach_android  { "serial": "emulator-5554", "target": "rem" }
snapshot        { "target": "rem", "limit": 40 }     # retry ได้ถ้าได้ 0 elements
screenshot      { "target": "rem" }
stop            { "target": "rem" }
```

หรือรัน binary ตรง ๆ แบบ stdio JSON-RPC (`mobile-runner mcp`) แล้วส่ง
`initialize` (protocolVersion `2025-06-18`) → `notifications/initialized` → `tools/call` ตามตัวอย่างใน
`mcp-transcript.jsonl` ของ evidence

### 5.4 Accept criteria ของหนึ่ง run (ห้ามผ่านแบบ transport-only)

| Check | เกณฑ์ผ่าน | ตัวอย่างค่าที่ผ่าน |
|:--|:--|:--|
| `snapshot` | > 1 element และมี element ของ `com.android.settings` จริง | 40 elements, 22 settings-owned, `homepage_title="Settings"` |
| `screenshot` | PNG 1080×1920 และ unique colors > 1 | 922 unique colors |
| ground truth | `adb exec-out screencap -p` ให้ภาพสีเดียวกับ MCP | 922 unique colors (ตรงกัน) |
| `stop` | `{"ok": true}` | PASS |
| cleanup | `adb devices` ว่าง และไม่มี qemu process | PASS |

## 6. Known limitations (ที่เจอจริง)

1. **`-gpu guest` ช้า** — หน้าหนึ่งใช้ ~20 วินาทีถึงจะ draw เสร็จ; `-gpu host` และ `swiftshader_indirect` ได้ภาพดำบน host นี้
2. **SystemUI ANR dialog** ("System UI isn't responding") โผล่บน guest renderer → ตั้ง `hide_error_dialogs 1` หรือกด Wait ก่อน snapshot
3. **`start_android` ไม่รับ `gpu=guest`** → ต้อง boot เอง + `attach_android` (ถ้า facade เพิ่ม enum ทีหลังค่อยใช้ `start_android` ได้)
4. **snapshot อาจคืน 0 elements ครั้งแรก** → retry 2–3 ครั้ง (proof นี้ผ่านครั้งที่ 2)
5. **`stop` ไม่ฆ่า emulator ที่ attach มา** — มันแค่ปล่อย session; ต้อง `adb emu kill` เอง (ดู §7)
6. **AVD stub ที่ `~/.android/avd/MobileRunner.avd`** (8K) หลงเหลือจาก spike → ถ้าไม่ตั้ง `ANDROID_AVD_HOME` emulator จะเจอ stub นี้; ลบได้เฉพาะเมื่อ Owner อนุมัติ
7. **iOS ยังไม่พิสูจน์** บนเครื่องนี้ (x86sim ต้องใช้ runtime แยก)
8. `mobile-runner studio` เปิด browser UI พร้อม private link — **ห้ามแชร์ link** และไม่ใช้ใน QA flow นี้

## 7. Cleanup checklist (ทุก run)

- [ ] `stop` ผ่าน MCP แล้ว (`{"ok": true}`)
- [ ] `adb emu kill` (ถ้า `adb devices` ยังเห็น `emulator-5554`)
- [ ] `adb devices` → "List of devices attached" ว่าง
- [ ] `pgrep -af qemu-system` → ไม่เหลือ process
- [ ] `pgrep -af "mobile-runner mcp"` → ไม่เหลือ process ค้าง
- [ ] ไม่มีไฟล์ใหม่ใน repo: `git status --short` เหมือนก่อน run (evidence อยู่ใน `bus/evidence/` ที่ gitignored)

## 8. QA evidence format (เก็บที่ `bus/evidence/`)

หนึ่ง run = หนึ่งโฟลเดอร์ `bus/evidence/<work-id>/` (เช่น `mobile-runner-spike-20270101/relocation/`)
ห้ามแตะ files ของผู้ทำคนก่อน

| ไฟล์ | เนื้อหา |
|:--|:--|
| `proof.log` | transcript ของ run (คำสั่ง + ผล + focus timeline) |
| `mcp-transcript.jsonl` | JSON-RPC ดิบทั้ง send/recv (ตรวจย้อนหลังได้ทุกบรรทัด) |
| `snapshot-settings.json` | snapshot response ดิบ (`structuredContent.elements`) |
| `mcp-screenshot-0.png` · `adb-screencap.png` | ภาพจาก MCP และจาก adb (ground truth) |
| `color-counts.log` | ขนาดภาพ + unique colors ของทั้งสองภาพ |
| `verdicts.json` | `{"initialize": "PASS", ...}` ต่อ check — **FAIL ถ้า check ใดไม่ผ่าน** |
| `SHA256SUMS` (แนะนำ) | `sha256sum` ของทุกไฟล์ข้างบน |

กฎ:
- **PASS ต้องมาจากตัวเลขจริง** ไม่ใช่คำอธิบาย ("snapshot ok" ที่ได้ FrameLayout เดี่ยว = FAIL)
- ภาพดำ = FAIL เสมอ (unique colors = 1)
- รายงาน `blocked` พร้อมหลักฐาน = ผลงานที่ถูกต้อง; รายงาน `PASS` โดยไม่มีหลักฐาน = failure ร้ายแรงที่สุด (rules/06-certification.md)

## 9. Troubleshooting

| อาการ | สาเหตุ | แก้ |
|:--|:--|:--|
| emulator ไม่ขึ้น "AVD not found" | ไม่ได้ตั้ง `ANDROID_AVD_HOME` หรือเจอ stub | ตั้ง env ตาม §3 |
| `boot_completed` ไม่มา | ไม่มี KVM / CPU ไม่รองรับ | `emulator -accel-check` · เปิด virtualization |
| Settings เปิดแล้วกลับไป launcher | `am start` ก่อน launcher settle | รอ `mCurrentFocus=.*nexuslauncher` ก่อน (§5.2) |
| snapshot คืน 0 elements / มีแต่ ANR dialog | SystemUI ANR | `hide_error_dialogs 1`, กด Wait, retry snapshot |
| screenshot ดำ | ใช้ `-gpu host`/`swiftshader_indirect` | ใช้ `-gpu guest` เท่านั้น |
| `adb devices` ยังเห็นเครื่องหลัง stop | attach mode ไม่ฆ่า emulator | `adb emu kill` แล้วรอ 5–10s |
| MCP ต่อไม่ได้ | env ใน MCP process ไม่ครบ | เช็ค `mcp.servers.mobile-runner.environment` ใน `opencode.jsonc` |

## 10. References

- `opencode.jsonc` → `mcp.servers.mobile-runner` (QA)
- `bus/evidence/mobile-runner-spike-20270101/VERDICT.md` — spike เดิม (plumbing)
- `bus/evidence/mobile-runner-spike-20270101/QA-VERDICT.md` — QA re-check รอบแรก (ภาพดำ)
- `bus/evidence/mobile-runner-spike-20270101/remediation/REMEDIATION-VERDICT.md` — root cause `-gpu guest` + หลักฐานการ render
- `bus/evidence/mobile-runner-spike-20270101/relocation/` — หลักฐานหลังย้าย install ถาวร (2027-01-01)
- `docs/ARCHITECTURE.md` · `rules/06-certification.md` · `sop/SOP-06-certification.md`
