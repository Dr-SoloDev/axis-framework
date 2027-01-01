# D3 — legal-tulya · ผลประเมิน (runner พิมพ์เอง)

- วันที่: 2026-11-10T00:43:45 · โค้ด: c7c665b
- out-dir: `bus/evidence/2026-11-10/d3-legal`
- harness sha256: `7f5e56614f63f22489eb850867b8815c9401733d198641da754abb5dda501739` (agent: `e34ed3f5f4d30ed968d3b3121441719e5a2c3cd78645ea4d2e00db7149a4edd8`)
- argv: `--out-dir bus/evidence/2026-11-10/d3-legal`
- รวม **20** เคส · PASS 20 · FAIL 0 · CRASH 0

| # | งาน | คาดว่าได้ | ได้จริง | ผล | root cause | หลักฐาน |
|:--:|:--|:--|:--|:--|:--|:--|
| 1 | info schema | ok · head legal-tulya · 3 specialists · data_root + human-review flag | ok | PASS | — | logs/case-01.jsonl |
| 2 | info runtime freshness | runtime block present | ok | PASS | — | logs/case-02.jsonl |
| 3 | info valid JSON + department | parses · department=legal · requires_human_review=true | ok | PASS | — | logs/case-03.jsonl |
| 4 | list default | count 3 · all require human review | ok | PASS | — | logs/case-04.jsonl |
| 5 | list limit=1 | count 1 | ok | PASS | — | logs/case-05.jsonl |
| 6 | list limit=0 | count 0 | ok | PASS | — | logs/case-06.jsonl |
| 7 | list limit huge/negative | 999->3 · -5->0 | ok | PASS | — | logs/case-07.jsonl |
| 8 | create valid review | ok · file exists · template sections · sha matches · human-review flag | ok · 227 chars · REVIEW-nda-acme.md | PASS | — | logs/case-08.jsonl |
| 9 | create invalid title | error invalid_title · no file | error · error=invalid_title | PASS | — | logs/case-09.jsonl |
| 10 | create traversal title | sanitized inside vault · no escape | ok · 222 chars · REVIEW-etc-evil.md | PASS | — | logs/case-10.jsonl |
| 11 | create 200-char title | ok · slug truncated to 64 | ok · 408 chars · REVIEW-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb.md | PASS | — | logs/case-11.jsonl |
| 12 | create empty brief | ok · (todo) placeholder | ok · 225 chars · REVIEW-empty-matter.md | PASS | — | logs/case-12.jsonl |
| 13 | create Thai-only title | error invalid_title (ASCII-only slug, known limitation) | error · error=invalid_title | PASS | — | logs/case-13.jsonl |
| 14 | create overwrite same title | 2 runs ok · mtime newer (overwritten) | run1: ok ‖ run2: ok | PASS | — | logs/case-14.jsonl |
| 15 | compliance 2 items | count 2 · all verdicts requires_human_review | ok | PASS | — | logs/case-15.jsonl |
| 16 | compliance empty | error empty_items | error · error=empty_items | PASS | — | logs/case-16.jsonl |
| 17 | compliance commas only | error empty_items | error · error=empty_items | PASS | — | logs/case-17.jsonl |
| 18 | compliance duplicates kept | count 2 · both require human review | ok | PASS | — | logs/case-18.jsonl |
| 19 | compliance single item | count 1 · requires human review | ok | PASS | — | logs/case-19.jsonl |
| 20 | create slash title stays inside | ok · file inside vault (slug a-b-c) | ok · 213 chars · REVIEW-a-b-c.md | PASS | — | logs/case-20.jsonl |

> ทุกเคสที่ขอถูกรายงานครบ (ไม่มี cherry-pick) · verdict คำนวณจาก `checks` ใน `results.json`
