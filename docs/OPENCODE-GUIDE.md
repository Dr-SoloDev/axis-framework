# 🖥️ ใช้ SoloCorp OS บน OpenCode (สำหรับคน + agent ที่เปิดลิงก์มานี้)

> **10 วิ:** นี่คือระบบปฏิบัติการองค์กรสำหรับ AI — เปิด repo นี้ใน OpenCode แล้วคุยกับ CEO ได้เลย
> **10 sec (EN):** org-OS for AI agents. Open this repo in OpenCode and talk to the CEO.

## สำหรับคน (Human quickstart)

```bash
curl -fsSL https://opencode.ai/v2/install | bash -s -- --version 2.6.6   # OpenCode V2 (pin 2.6.6)
opencode --version   # ต้องเห็น v2.6.6; ถ้าเห็น 1.x ใช้ ~/.opencode/bin/opencode

git clone https://github.com/Dr-SoloDev/axis-framework.git
cd axis-framework
python3 scripts/setup-outside.py     # .venv + deps + แปลง absolute path ใน opencode.jsonc ให้เป็น clone นี้
opencode run --agent axis-ceo -m opencode/deepseek-v4.1-flash-free "สวัสดี"   # ไม่มี key ก็ลองได้ (free model)
# หรือใส่ key ของตัวเอง: opencode auth login → opencode "@ceo-turbo สวัสดี"
```

> ⚠️ **บนเครื่องใหม่ (ทดสอบ clone สะอาดบนเครื่องทีม · 2026-12-20 — ยังไม่มีมนุษย์ภายนอก):** `mcp.servers` ใน `opencode.jsonc` มี 13 รายการ (เปิด 11 · ปิด 2 คือ `stealth-browser` + `outreach`) — 12 ตัวฝัง absolute path เฉพาะเครื่องทีม AXIS: 10 ตัวชี้ `/data/projects/Lab-solocorp-os2.4/.venv/bin/python3` (รวม `outreach` ที่ปิดอยู่) · 2 ตัวชี้ `/home/drsolodev/axis-legal-mcp` และ `/home/drsolodev/axis-sales-mcp` (`stealth-browser` ปิดอยู่และใช้ path relative `tools/stealth-browser-mcp/...`)
> → `scripts/setup-outside.py` สร้าง `.venv` + ติดตั้ง `requirements.txt` + แปลง absolute path เป็น clone ของคุณ (absolute ตาม Worktree MCP Contract) + ปิด `legal-new`/`sales-new` ให้ถ้าไม่มี repo ภายนอก
> · **ใช้ได้ทันที:** อ่าน `rules/` `profiles/` `docs/` + คุยกับ CEO agent · รายละเอียด: [`docs/rung1/OUTSIDER-KIT.md`](rung1/OUTSIDER-KIT.md) «เริ่มตรงไหนก่อน»
> · **ต้องใช้ OpenCode V2** — repo ทดสอบกับ **2.6.6** (`@opencode/cli` latest ณ 2026-12-20); CLI v1.19.x ปฏิเสธ permission rules แบบ V2

1. คุยกับ **CEO เทอโบ** ก่อนเสมอ — บอกงานภาษาคนได้เลย
2. งานใหญ่ → CEO จะแตกงานแล้วเปิด **ห้องแยกให้แต่ละแผนก** (ดูหัวข้อ multi-chat)
3. ไม่ต้องรู้คำสั่งเยอะ — เริ่มด้วย `/status` (ดูสุขภาพ) และ `/workspace` (เปิดห้องแผนก)

**อะไรใช้ได้เลย / อะไรต้องเปิด service ก่อน:**

| ใช้ได้ทันที ✅ | ต้องเปิด service ก่อน 🔌 |
|---|---|
| คุย วางแผน `/workspace` เปิดห้องแผนก | Central Bus (`:8099`) — งานผ่านคิว/bus |
| อ่าน profiles/rules ทั้งหมด | MCP server — skills ขั้นสูง |
| `/handoff` `/audit` (ระดับเอกสาร) | `/triage` `/mirror` `/orchestrate` (ต้องมี workers+bus) |

## สำหรับ agent (ที่ถูกโยนลิงก์ repo นี้มาให้อ่าน)

อ่านตามลำดับนี้ (อย่าข้าม):
1. `AGENTS.md` — กติกาห้องเครื่อง (hierarchy, session, safety, test)
2. `rules/INDEX.md` — พฤติกรรม 6 ไฟล์ (30 วินาที)
3. `profiles/INDEX.md` — สารบบแผนก (ใครทำอะไร)
4. งานที่ได้รับมอบ — ทำใน branch ใหม่ ส่งหลักฐาน ไม่แตะ `main` ตรง

ข้อตกลง:
- ภาษาไทยก่อน (technical terms ภาษาอังกฤษได้)
- Head ไม่ลงมือเอง — delegate ให้ specialist
- รายงานกลับแบบ: สรุป + ไฟล์ที่แตะ + ติดขัด + ส่งต่อให้ใคร
- ห้าม commit `.env` / ไฟล์ runtime (`*.db-shm`, `*.db-wal`, logs)

## 🏢 Multi-chat: 1 แผนก = 1 ห้อง (`/workspace`)

**Manual (คนเปิด):** เปิดแชทใหม่ ตั้งชื่อแท็บ `[แผนก]+งาน` วาง context bundle
**Autonomous (ระบบเปิดเอง — พิสูจน์แล้ว):**
`opencode run --agent <slug> --title "[แผนก] งาน" --format json "<bundle>"`
(รันใน repo root · ตามงาน `session list` · เก็บ `export` · ปิด `session delete`)

แทน subagent ภายนอก — เปิดแชทใหม่ใน OpenCode Desktop ตั้งชื่อแท็บ `[แผนก]+งาน`:

```
/workspace [แผนก] [งาน]     เช่น /workspace ช่างฟูล แก้บั๊กตาชั่ง
```

skill `skills/@axis/cross-dept/dept-workspace/SKILL.md` จะประกอบ
context bundle (ตัวตน+งาน+บริบท+กติกาส่งกลับ) ให้ — ก็อปไปวางในแชทใหม่ได้เลย

## 🌱 Fork ไปปรับใช้ (หนึ่งแกน หลายตัวตน)

- เปลี่ยนชื่อ/นิสัยแผนกได้อิสระที่ `profiles/*/SOUL.md` แล้วรัน `/deploy full`
- อย่าแตะสัญญา core: โครง SOUL 5-layer, `rules/` behavior, API bus (ดู `docs/ARCHITECTURE.md`)
- อยากเริ่มเบาๆ: ดู starter pack 12 แผนก + `rename.py` (ถาม-ตอบ 25 ข้อได้บริษัทชื่อตัวเอง)
- เจอหลักการก่อนแตะอะไร: `PRINCIPLES.md` ⚖️
