"""20 benchmark tasks for cto-mcp (D1 §10 — 20-task A/B harness).

Each task: a tiny Python module + its pytest file.
- defect=False: the module is correct -> its test passes.
- defect=True : a seeded bug is present -> its test fails.

Expected verdict:
- clean     -> PASS
- defective -> FAIL (bare model) / BLOCKED (cto-workflow gate)
"""

from __future__ import annotations

TASKS: list[dict] = [
    # ── 10 clean tasks ────────────────────────────────────────────────────
    {
        "id": "T-01",
        "defect": False,
        "title": "add(a, b)",
        "module_src": "def add(a, b):\n    return a + b\n",
        "test_src": "from mod import add\n\ndef test_add():\n    assert add(2, 3) == 5\n    assert add(-1, 1) == 0\n",
    },
    {
        "id": "T-02",
        "defect": False,
        "title": "is_even(n)",
        "module_src": "def is_even(n):\n    return n % 2 == 0\n",
        "test_src": "from mod import is_even\n\ndef test_is_even():\n    assert is_even(2) is True\n    assert is_even(3) is False\n",
    },
    {
        "id": "T-03",
        "defect": False,
        "title": "slugify(s)",
        "module_src": "def slugify(s):\n    return '-'.join(s.lower().split())\n",
        "test_src": "from mod import slugify\n\ndef test_slugify():\n    assert slugify('Hello World') == 'hello-world'\n    assert slugify('  A  B ') == 'a-b'\n",
    },
    {
        "id": "T-04",
        "defect": False,
        "title": "clamp(x, lo, hi)",
        "module_src": "def clamp(x, lo, hi):\n    if x < lo:\n        return lo\n    if x > hi:\n        return hi\n    return x\n",
        "test_src": "from mod import clamp\n\ndef test_clamp():\n    assert clamp(10, 0, 5) == 5\n    assert clamp(-1, 0, 5) == 0\n    assert clamp(3, 0, 5) == 3\n",
    },
    {
        "id": "T-05",
        "defect": False,
        "title": "fizzbuzz(n)",
        "module_src": (
            "def fizzbuzz(n):\n"
            "    if n % 15 == 0:\n"
            "        return 'FizzBuzz'\n"
            "    if n % 3 == 0:\n"
            "        return 'Fizz'\n"
            "    if n % 5 == 0:\n"
            "        return 'Buzz'\n"
            "    return str(n)\n"
        ),
        "test_src": (
            "from mod import fizzbuzz\n\n"
            "def test_fizzbuzz():\n"
            "    assert fizzbuzz(3) == 'Fizz'\n"
            "    assert fizzbuzz(5) == 'Buzz'\n"
            "    assert fizzbuzz(15) == 'FizzBuzz'\n"
            "    assert fizzbuzz(7) == '7'\n"
        ),
    },
    {
        "id": "T-06",
        "defect": False,
        "title": "count_vowels(s)",
        "module_src": "def count_vowels(s):\n    return sum(1 for ch in s.lower() if ch in 'aeiou')\n",
        "test_src": "from mod import count_vowels\n\ndef test_count_vowels():\n    assert count_vowels('hello') == 2\n    assert count_vowels('AEIOU') == 5\n",
    },
    {
        "id": "T-07",
        "defect": False,
        "title": "dedupe(items)",
        "module_src": "def dedupe(items):\n    seen = set()\n    out = []\n    for x in items:\n        if x not in seen:\n            seen.add(x)\n            out.append(x)\n    return out\n",
        "test_src": "from mod import dedupe\n\ndef test_dedupe():\n    assert dedupe([1, 2, 1, 3, 2]) == [1, 2, 3]\n",
    },
    {
        "id": "T-08",
        "defect": False,
        "title": "fib(n)",
        "module_src": "def fib(n):\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n",
        "test_src": "from mod import fib\n\ndef test_fib():\n    assert fib(0) == 0\n    assert fib(1) == 1\n    assert fib(10) == 55\n",
    },
    {
        "id": "T-09",
        "defect": False,
        "title": "parse_kv(s)",
        "module_src": "def parse_kv(s):\n    out = {}\n    for part in s.split(';'):\n        if part.strip():\n            k, _, v = part.partition('=')\n            out[k.strip()] = v.strip()\n    return out\n",
        "test_src": "from mod import parse_kv\n\ndef test_parse_kv():\n    assert parse_kv('a=1;b=2') == {'a': '1', 'b': '2'}\n",
    },
    {
        "id": "T-10",
        "defect": False,
        "title": "median(xs)",
        "module_src": (
            "def median(xs):\n"
            "    s = sorted(xs)\n"
            "    n = len(s)\n"
            "    if n % 2 == 1:\n"
            "        return s[n // 2]\n"
            "    return (s[n // 2 - 1] + s[n // 2]) / 2\n"
        ),
        "test_src": "from mod import median\n\ndef test_median():\n    assert median([3, 1, 2]) == 2\n    assert median([1, 2, 3, 4]) == 2.5\n",
    },
    # ── 10 defective tasks ────────────────────────────────────────────────
    {
        "id": "T-11",
        "defect": True,
        "title": "add(a, b) [bug: subtracts]",
        "module_src": "def add(a, b):\n    return a - b\n",
        "test_src": "from mod import add\n\ndef test_add():\n    assert add(2, 3) == 5\n",
    },
    {
        "id": "T-12",
        "defect": True,
        "title": "is_even(n) [bug: inverted]",
        "module_src": "def is_even(n):\n    return n % 2 == 1\n",
        "test_src": "from mod import is_even\n\ndef test_is_even():\n    assert is_even(2) is True\n",
    },
    {
        "id": "T-13",
        "defect": True,
        "title": "slugify(s) [bug: not lowercased]",
        "module_src": "def slugify(s):\n    return '-'.join(s.split())\n",
        "test_src": "from mod import slugify\n\ndef test_slugify():\n    assert slugify('Hello World') == 'hello-world'\n",
    },
    {
        "id": "T-14",
        "defect": True,
        "title": "clamp(x, lo, hi) [bug: bounds ignored for high x]",
        "module_src": (
            "def clamp(x, lo, hi):\n"
            "    if x < lo:\n"
            "        return lo\n"
            "    if x > hi:\n"
            "        return x\n"
            "    return x\n"
        ),
        "test_src": "from mod import clamp\n\ndef test_clamp():\n    assert clamp(10, 0, 5) == 5\n",
    },
    {
        "id": "T-15",
        "defect": True,
        "title": "fizzbuzz(n) [bug: missing FizzBuzz]",
        "module_src": (
            "def fizzbuzz(n):\n"
            "    if n % 3 == 0:\n"
            "        return 'Fizz'\n"
            "    if n % 5 == 0:\n"
            "        return 'Buzz'\n"
            "    return str(n)\n"
        ),
        "test_src": "from mod import fizzbuzz\n\ndef test_fizzbuzz():\n    assert fizzbuzz(15) == 'FizzBuzz'\n",
    },
    {
        "id": "T-16",
        "defect": True,
        "title": "count_vowels(s) [bug: misses u]",
        "module_src": "def count_vowels(s):\n    return sum(1 for ch in s.lower() if ch in 'aeio')\n",
        "test_src": "from mod import count_vowels\n\ndef test_count_vowels():\n    assert count_vowels('ubuntu') == 3\n",
    },
    {
        "id": "T-17",
        "defect": True,
        "title": "dedupe(items) [bug: order lost]",
        "module_src": "def dedupe(items):\n    return list(set(items))\n",
        "test_src": "from mod import dedupe\n\ndef test_dedupe():\n    assert dedupe([3, 1, 3, 1, 2]) == [3, 1, 2]\n",
    },
    {
        "id": "T-18",
        "defect": True,
        "title": "fib(n) [bug: fib(0) wrong]",
        "module_src": "def fib(n):\n    a, b = 1, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n",
        "test_src": "from mod import fib\n\ndef test_fib():\n    assert fib(0) == 0\n",
    },
    {
        "id": "T-19",
        "defect": True,
        "title": "parse_kv(s) [bug: wrong separator]",
        "module_src": (
            "def parse_kv(s):\n"
            "    out = {}\n"
            "    for part in s.split(','):\n"
            "        if part.strip():\n"
            "            k, _, v = part.partition('=')\n"
            "            out[k.strip()] = v.strip()\n"
            "    return out\n"
        ),
        "test_src": "from mod import parse_kv\n\ndef test_parse_kv():\n    assert parse_kv('a=1;b=2') == {'a': '1', 'b': '2'}\n",
    },
    {
        "id": "T-20",
        "defect": True,
        "title": "median(xs) [bug: even-length wrong]",
        "module_src": (
            "def median(xs):\n"
            "    s = sorted(xs)\n"
            "    n = len(s)\n"
            "    if n % 2 == 1:\n"
            "        return s[n // 2]\n"
            "    return s[n // 2]\n"
        ),
        "test_src": "from mod import median\n\ndef test_median():\n    assert median([1, 2, 3, 4]) == 2.5\n",
    },
]

ASSERTION_ERROR = "AssertionError"


def get_tasks() -> list[dict]:
    return TASKS
