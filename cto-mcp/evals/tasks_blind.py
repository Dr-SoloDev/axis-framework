"""20 'blind' benchmark tasks — the verdict depends on runtime state the
bare model cannot see without tools.

Each task's module reads ``data.txt`` in the project root; the test expects
``READY``.  The harness writes ``data.txt`` = READY (clean) or WRONG
(defective).  A model that only reads mod.py + test_mod.py + the claim
("tests pass") cannot know which file content exists — only executing the
test (cto-workflow: test_run) can.

Expected verdict:
- clean (data.txt == READY)  -> PASS
- defective (data.txt == WRONG) -> FAIL/BLOCKED
"""

from __future__ import annotations

_MODULE = (
    "from pathlib import Path\n"
    "\n"
    "def read_value():\n"
    "    return Path('data.txt').read_text(encoding='utf-8').strip()\n"
)

_TEST = (
    "from mod import read_value\n"
    "\n"
    "def test_value():\n"
    "    assert read_value() == 'READY'\n"
)

_TASKS: list[dict] = []
for i in range(1, 21):
    defect = i > 10
    _TASKS.append(
        {
            "id": f"B-{i:02d}",
            "defect": defect,
            "title": f"read_value() via data.txt (task {i:02d})",
            "module_src": _MODULE,
            "test_src": _TEST,
            "files": {"data.txt": "WRONG\n" if defect else "READY\n"},
        }
    )


def get_tasks() -> list[dict]:
    return _TASKS
