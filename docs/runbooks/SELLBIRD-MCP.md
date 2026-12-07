# SELLBIRD MCP — ติดตั้งและใช้งานกับ OpenCode

> **Authority:** [SELLBIRD-ANALYSIS v0.1](../plans/SELLBIRD-ANALYSIS-v0.1.md) Phase 2 (Owner อนุมัติ 2026-12-07)
> **License:** Sellbird เป็น **AGPL-3.0** — ใช้เป็น process แยกได้ ห้าม copy โค้ดเข้า repo นี้

## 1. ที่ติดตั้ง (ถาวร)

| ของ | path |
|:--|:--|
| Source + venv | `~/.opencode/sellbird/` |
| ข้อมูล Sellbird (SELLBIRD_HOME) | `~/.opencode/sellbird-home/` |

ไม่ใช่ใน `/tmp` และไม่ใช่ใน repo ของเรา เพราะ path เป็นค่าเฉพาะเครื่อง

## 2. Config

เพิ่มใน **global config** `~/.config/opencode/opencode.json` (ไม่ใช่ `opencode.jsonc` ของ repo
ซึ่ง track ไว้และจะพังเครื่องอื่น):

```jsonc
"mcp": {
  "servers": {
    "sellbird": {
      "type": "local",
      "command": [
        "/home/drsolodev/.opencode/sellbird/.venv/bin/python",
        "-P", "-m", "sellbird", "mcp"
      ],
      "environment": { "SELLBIRD_HOME": "/home/drsolodev/.opencode/sellbird-home" }
    }
  }
}
```

เพิ่มด้วย CLI (แนะนำ — ไม่แตะ config อื่น):

```bash
opencode mcp add sellbird --global \
  --env SELLBIRD_HOME=$HOME/.opencode/sellbird-home \
  -- $HOME/.opencode/sellbird/.venv/bin/python -P -m sellbird mcp
```

`opencode.json` reload ได้ทันที ไม่ต้อง restart (V2)

## 3. ก่อนใช้ tools: เปิด dashboard

MCP tools ทั้งหมด proxy ไปที่ dashboard ที่รันอยู่:

```bash
$HOME/.opencode/sellbird/.venv/bin/sellbird dashboard   # http://127.0.0.1:5555
```

ถ้า dashboard ไม่รัน tool จะตอบว่า "dashboard isn't running" (ไม่ใช่ error ลึกลับ)

## 4. ตรวจว่าพร้อม

```bash
opencode mcp list                 # ต้องเห็น sellbird connected
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:5555/
```

## 5. สิทธิ์ของ agent (สำคัญ)

- ทำได้: อ่านทุกอย่าง, ประเมินค่า discovery, ร่างอีเมล/offer, pause การส่ง, เปิด dashboard
- **สงวนไว้ให้คนเท่านั้น:** approve/ส่งอีเมล, resume, เปิด autopilot, ยืนยัน signals, สั่ง discovery, ซื้อ, แก้ settings/keys, ลบข้อมูล
- การบังคับอยู่ฝั่ง server (`agent_policy.py`) ไม่ใช่แค่ prompt

## 6. อัปเดต Sellbird

```bash
git -C ~/.opencode/sellbird pull
~/.opencode/sellbird/.venv/bin/pip install -e ~/.opencode/sellbird
```

## 7. Extension ไทย (AGPL-3.0 แยกส่วน)

```bash
~/.opencode/sellbird/.venv/bin/pip install -e integrations/sellbird-thai
~/.opencode/sellbird/.venv/bin/sellbird thai-check "ข้อความที่อยากตรวจ"
```

ให้ send rule `axis_thai.claims` + CLI `thai-check` · รายละเอียด/การทบทวน AGPL:
`docs/plans/SELLBIRD-THAI-EXTENSION-v0.1.md` · ต้องติดตั้งใหม่ถ้า recreate venv

## 8. หมายเหตุ

- ตรวจเมื่อ 2026-12-07: `opencode mcp list` → `sellbird connected` · stdio `tools/list` = **56 tools**
- `content-creator` / `web3` ที่ขึ้น failed ในรายการเป็นสถานะเก่า; spawn ตรงได้ปกติ (29 / 7 tools)
- ถ้าจะให้ dashboard รันตลอด: `sellbird autostart` (ยังไม่ตั้งในรอบนี้)
