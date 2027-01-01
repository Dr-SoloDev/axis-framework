# D3 — product-produck · ผลประเมิน (runner พิมพ์เอง)

- วันที่: 2026-11-09T23:39:43 · โค้ด: 7bf0bd8
- out-dir: `bus/evidence/2026-11-09/d3-product`
- harness sha256: `4d1d985287e44d6a1b67aeb1e55dea0dfc2c2a8db068ab213d9109470804aa9f` (agent: `ef6480a963e3c2d6cb091d48957a4332844a413b53c3d9fb33c205d2c1a01120`)
- argv: `--out-dir bus/evidence/2026-11-09/d3-product`
- รวม **20** เคส · PASS 20 · FAIL 0 · CRASH 0

| # | งาน | คาดว่าได้ | ได้จริง | ผล | root cause | หลักฐาน |
|:--:|:--|:--|:--|:--|:--|:--|
| 1 | info schema | ok · head product-produck · 3 specialists · data_root | ok | PASS | — | logs/case-01.jsonl |
| 2 | info runtime freshness | runtime block present | ok | PASS | — | logs/case-02.jsonl |
| 3 | info valid JSON + department | parses · department=product | ok | PASS | — | logs/case-03.jsonl |
| 4 | list default | count 3 | ok | PASS | — | logs/case-04.jsonl |
| 5 | list limit=2 | count 2 | ok | PASS | — | logs/case-05.jsonl |
| 6 | list limit=0 | count 0 | ok | PASS | — | logs/case-06.jsonl |
| 7 | list limit huge/negative | 999->3 · -5->0 | ok | PASS | — | logs/case-07.jsonl |
| 8 | create valid PRD | ok · file exists · template sections · sha matches | ok · 290 chars · PRD-app-shell.md | PASS | — | logs/case-08.jsonl |
| 9 | create invalid title | error invalid_title · no file | error · error=invalid_title | PASS | — | logs/case-09.jsonl |
| 10 | create traversal title | sanitized inside drafts · no escape | ok · 279 chars · PRD-etc-evil.md | PASS | — | logs/case-10.jsonl |
| 11 | create 200-char title | ok · slug truncated to 64 | ok · 465 chars · PRD-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.md | PASS | — | logs/case-11.jsonl |
| 12 | create empty brief | ok · (todo) placeholder | ok · 281 chars · PRD-empty-brief.md | PASS | — | logs/case-12.jsonl |
| 13 | create Thai-only title | error invalid_title (ASCII-only slug, known limitation) | error · error=invalid_title | PASS | — | logs/case-13.jsonl |
| 14 | create overwrite same title | 2 runs ok · mtime newer (overwritten) | run1: ok ‖ run2: ok | PASS | — | logs/case-14.jsonl |
| 15 | prioritize 3 items | ranks 1,2,3 in input order | ok | PASS | — | logs/case-15.jsonl |
| 16 | prioritize empty | error empty_items | error · error=empty_items | PASS | — | logs/case-16.jsonl |
| 17 | prioritize commas only | error empty_items | error · error=empty_items | PASS | — | logs/case-17.jsonl |
| 18 | prioritize duplicates | count 3 · ranks 1,2,3 (kept, not deduped) | ok | PASS | — | logs/case-18.jsonl |
| 19 | prioritize single item | count 1 · rank 1 | ok | PASS | — | logs/case-19.jsonl |
| 20 | create slash title stays inside | ok · file inside drafts (slug a-b-c) | ok · 270 chars · PRD-a-b-c.md | PASS | — | logs/case-20.jsonl |

> ทุกเคสที่ขอถูกรายงานครบ (ไม่มี cherry-pick) · verdict คำนวณจาก `checks` ใน `results.json`
