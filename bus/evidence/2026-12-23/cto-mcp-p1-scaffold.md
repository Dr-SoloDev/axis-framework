# CTO-MCP P1 Scaffold — Evidence (2026-12-23)

- **What:** standalone cto-mcp package (P1 per docs/plans/CTO-MCP-STANDALONE-v0.1.md)
- **Where:** `cto-mcp/` (29 files, no __pycache__; D1 §4 layout)
- **Maker:** CEO (เทอโบ) · not yet checker-reviewed (maker ≠ checker next: D2 review)

## Unit tests — exit 0
```
$ python -m pytest tests -q -o addopts=""   # from cto-mcp/
...........................                                              [100%]
27 passed in 2.05s
```

## Stdio MCP smoke (real client ↔ server, exit 0)
```
$ python /tmp/cto_mcp_smoke.py   # mcp.client.stdio_client -> python -m cto_mcp.server
tools: 9 ['artifact_register', 'cto_health', 'cto_playbook', 'evidence_record', 'gate_check', 'handoff_confirm', 'handoff_get', 'handoff_validate', 'test_run']
health: healthy {'config': True, 'storage_writable': True, 'ledger': True, 'suites': True}
validate: True
confirm: True acknowledged
confirm-unvalidated: False handoff_not_validated
test_run: passed exit 0
gate: PASS ['evidence_count', 'no_blocking_evidence', 'evidence_hash_match']
handoff_get: True events 8
unknown_suite: unknown_suite
ledger rows: 26 ok: True
SMOKE PASS exit 0
```

## Files + sha256
```
b9731fa540ba32eecb4a5871bf30f19c8731ad7e9142fed5f99f5b7e7bd1b0b9  cto-mcp/cto.config.example.json
202c993c5093cead2d5508239d7bb2793b8e1f53b8b6531956788d35b3becf6a  cto-mcp/cto_mcp/config.py
65938cef0cc9b5a59ade36f41c38748075132693b4666bd29c3103db331129f3  cto-mcp/cto_mcp/context.py
096b5b874e4eaf15f3c6ba0b0e529e4fd8e586de8d54f886a6a9ccd611c8c5cc  cto-mcp/cto_mcp/__init__.py
3e3bda862611a39736078fe4e06c36d491da24f9f7b74509ab29959f06fe6b4e  cto-mcp/cto_mcp/ledger.py
a98cb6db6021264c664b28cf5fd9884d95f505934337b73e4c6fc81e51465666  cto-mcp/cto_mcp/paths.py
b3ab6146a2b5ae6e106c291af23f6bbcf7ce005100d11dff0e6f13a04a09020f  cto-mcp/cto_mcp/prompts/checklists/release.md
eda5346cdf2c63a0e43e502ad975eb32c35e28da5b205abf2f994526c6fe45b0  cto-mcp/cto_mcp/prompts/checklists/review.md
32d3b0767ba1da92312a4bbe359e070c53efcf8065448ed1f9e62515a0ee63eb  cto-mcp/cto_mcp/prompts/cto_soul.template.md
8f928c1bdc26e0cb8e2eb198a2156ee681955d82133f78ba43011b40caaed2f5  cto-mcp/cto_mcp/prompts/routing_matrix.template.md
1215511accacecb93094fd083e33a6b3e9af460e09dd4d8c0ed775573ce68126  cto-mcp/cto_mcp/prompts/team/devops-automator.md
03fdb8085b4a2a761135884e2e3558f32b41ea0c94e92ea1f4ede54b9959d4bc  cto-mcp/cto_mcp/prompts/team/frontend-developer.md
38773a01af244a0500e140634fbbbfdd0613bba58cdeb5b24308ed00a949efe7  cto-mcp/cto_mcp/prompts/team/incident-response-commander.md
f1377e2c7c7698d46fb4633802b2901890ae3c78191e0624bbbbb14a9a6843db  cto-mcp/cto_mcp/prompts/team/minimal-change-engineer.md
186ee602b0b6ba1246585ab8422a963ff78f5323205b19b2e0ee70cc9b656571  cto-mcp/cto_mcp/prompts/team/mobile-app-builder.md
efff22c4db8c2f34b15247d9f00a653071e6dd20ef0e2c9f40e0fe7111c7b38e  cto-mcp/cto_mcp/prompts/team/sre.md
c0cafcea258b5f7ba8c5751aec89a0665c36c3e34b6a6338df777d3fc98331a5  cto-mcp/cto_mcp/prompts/team/technical-writer.md
e6ea9569d22a6682fedfdf2ec0d4a063c5962ee5a51bf73de7be192e29b8cefb  cto-mcp/cto_mcp/prompts/team/workflow-architect.md
43ffc04816af53910b7b3047c75058e8f8a96a4e3e2a21336fe9dd08a38b4652  cto-mcp/cto_mcp/recorder.py
073305091b342c6b40977ded2489f15cc80b9f9b1dc8f453c44a3d0cfaa79a60  cto-mcp/cto_mcp/server.py
cdbaf1156cff5b1da8db54455a8c4a4c5f4f603baf15b8b8bafbcb606259da0b  cto-mcp/cto_mcp/tools/evidence.py
508f22c7a6056e42bf3da47da874ea867486fe4b78cf77478d5ac3e3722ab8e2  cto-mcp/cto_mcp/tools/gate.py
ebad35538325893fef56a8ed308a78495dbce151285ac14409fe96543590c143  cto-mcp/cto_mcp/tools/handoff.py
f3d711e1384cd6295c38f0c7c2cda028600ec2db3064ec00899efde26b9586e5  cto-mcp/cto_mcp/tools/__init__.py
5a6a7b994af6adbd9aa9670d516c99280cfeaad576670959d2a82739f59dc00a  cto-mcp/cto_mcp/tools/playbook.py
43cd9a64f335333f55561415fd18ba1e9b2252ca2cd5d638210a266085463462  cto-mcp/cto_mcp/tools/testrunner.py
d21479ae9847cdbf316aeb676750bc4de9ca2303dda476c3afaadabf8713071b  cto-mcp/pyproject.toml
fd7063f0c0a5fda343d49b193015be428d13a8f6c858203fc6949ad6c046830b  cto-mcp/README.md
0930b39637e45244e6758c3a9a0110cc02fa953a439613a8e7ead167d2473c6a  cto-mcp/tests/test_cto_mcp.py
```
