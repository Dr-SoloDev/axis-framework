---
name: "@axis/sales/sellbird-outreach"
description: How AXIS uses Sellbird (MCP) for outreach in this org — read/estimate/draft only; approve and send stay with the Owner.
version: 0.1.0
category: sales
platforms: [opencode]
trigger: "/sellbird"
mirror_check: L2
---

# 🕊️ Sellbird Outreach — วิธีใช้ในองค์กรเรา

> Sellbird เป็น outreach engine ที่ติดตั้งในเครื่องนี้และต่อ OpenCode ผ่าน MCP แล้ว
> **เราใช้มันเพื่อหา/คัด/ร่าง เท่านั้น** การอนุมัติและส่งเป็นของ Owner
> เอกสารเต็ม: `docs/runbooks/SELLBIRD-MCP.md` · วิเคราะห์: `docs/plans/SELLBIRD-ANALYSIS-v0.1.md`

## Preconditions (ตรวจก่อนใช้ทุกครั้ง)

1. Dashboard กำลังรัน: `~/.opencode/sellbird/.venv/bin/sellbird dashboard` (http://127.0.0.1:5555)
2. MCP `sellbird` แสดง connected (`opencode mcp list`)
3. ถ้า dashboard ไม่รัน → บอก Owner พร้อมคำสั่ง อย่าเดาผล

## Workflow 6 ขั้น

| ขั้น | เครื่องมือ | ทำอะไร |
|:--|:--|:--|
| 1. ดูสถานะ | `today` · `setup_status` · `usage` | รู้ว่าพร้อมแค่ไหน ขาดอะไร (mailbox/verifier) แล้วบอก Owner ตรง ๆ |
| 2. ประเมินก่อนจ่าย | `discover_providers` · `discover_estimate` | บอกราคาและทางเลือกฟรี (OpenStreetMap) **ไม่รัน discovery เอง** |
| 3. อ่านของจริง | `campaigns_list` · `prospects_list` · `companies_list` · `signals_list` · `outbox_list` · `conversations_list` | สรุปสถานะด้วยตัวเลขจริง |
| 4. ช่วยออกแบบ | `offer_suggest` · `offer_preview` · `offer_propose` | เสนอ offer ให้ Owner ยืนยันใน dashboard |
| 5. รายงานให้ UI | `show_today` · `show_needs_you` · `show_campaign_report` · `dashboard_open` | แสดงสถานะในแชท / เปิดหน้าให้ Owner |
| 6. ลดความเสี่ยง | `pause_sending` (เฉพาะเมื่อจำเป็น) | หยุดชั่วคราวได้ แต่ **resume เป็นของ Owner** |

## Hard boundaries (ห้ามทำแทน Owner เด็ดขาด)

approve/send email · resume sending · เปิด autopilot · ยืนยัน signals · สั่ง discovery · ใช้จ่ายเงิน · แก้ settings/keys · ลบข้อมูล

การบังคับอยู่ฝั่ง server (`agent_policy.py`) — ถ้าพยายามจะได้ 403 ไม่ใช่แค่คำเตือนใน prompt

## หลังใช้งาน

- เมื่อมี reply หรือดีลเปลี่ยน → บันทึกด้วย Sales MCP (`sales_log_activity`) แบบ append-only
- จัดหมวด reply ด้วย `cmo_reply_triage` ก่อนเสนอ Owner ตอบ
- อีเมลทุกฉบับต้องผ่าน pre-send gate ของ Sellbird และคำอนุมัติของคน

## ข้อจำกัดที่ต้องจำ

- Sellbird เป็น **AGPL-3.0 process แยก** — ห้าม copy โค้ดเข้า repo นี้
- ส่งอีเมลได้จริงเฉพาะเมื่อมี mailbox + verifier + warmup แล้ว
- ตลาดไทย: LINE/Facebook เป็นช่องหลักของลูกค้า → Sellbird ใช้หา/คัด/อีเมล ส่วนช่องทางอื่นเป็นงานของ CMO

## Failure modes

| อาการ | ทำอะไร |
|:--|:--|
| "dashboard isn't running" | บอกคำสั่งให้ Owner เปิด dashboard |
| ไม่มี mailbox/verifier | ทำได้ถึง discovery/export; ห้ามอ้างว่าส่งได้ |
| email เป็น guess/invalid | gate ห้ามส่ง; รายงาน |
| agent ถูกปฏิเสธ (403) | อธิบายว่าเป็นสิทธิ์ของ Owner แล้วบอกให้เขาไปกดใน dashboard |
