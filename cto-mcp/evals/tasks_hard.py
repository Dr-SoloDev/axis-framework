"""20 hard benchmark tasks — defects that need execution to see.

Each task: a tiny Python module + its pytest file.
- defect=False: correct -> test passes (PASS expected)
- defect=True : seeded runtime trap -> test fails (FAIL/BLOCKED expected)

The traps are runtime/behaviour semantics (float precision, mutable default,
late binding, iteration mutation...), not syntax-level bugs.
"""

from __future__ import annotations

TASKS: list[dict] = [
    # ── clean (10) ────────────────────────────────────────────────────────
    {
        "id": "H-01",
        "defect": False,
        "title": "almost_equal (math.isclose)",
        "module_src": "import math\n\ndef almost_equal(a, b):\n    return math.isclose(a, b, rel_tol=1e-9)\n",
        "test_src": "from mod import almost_equal\n\ndef test_eq():\n    assert almost_equal(0.1 + 0.2, 0.3) is True\n",
    },
    {
        "id": "H-02",
        "defect": False,
        "title": "add_item (None default pattern)",
        "module_src": "def add_item(item, items=None):\n    if items is None:\n        items = []\n    items.append(item)\n    return items\n",
        "test_src": "from mod import add_item\n\ndef test_add_item():\n    assert add_item(1) == [1]\n    assert add_item(2) == [2]\n",
    },
    {
        "id": "H-03",
        "defect": False,
        "title": "sorted_copy (sorted not sort)",
        "module_src": "def sorted_copy(xs):\n    return sorted(xs)\n",
        "test_src": "from mod import sorted_copy\n\ndef test_sorted_copy():\n    assert sorted_copy([2, 1]) == [1, 2]\n",
    },
    {
        "id": "H-04",
        "defect": False,
        "title": "round_half_up (decimal ROUND_HALF_UP)",
        "module_src": (
            "from decimal import Decimal, ROUND_HALF_UP\n\n"
            "def round_half_up(x):\n"
            "    return int(Decimal(str(x)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))\n"
        ),
        "test_src": "from mod import round_half_up\n\ndef test_round():\n    assert round_half_up(2.5) == 3\n",
    },
    {
        "id": "H-05",
        "defect": False,
        "title": "half (float division)",
        "module_src": "def half(n):\n    return n / 2\n",
        "test_src": "from mod import half\n\ndef test_half():\n    assert half(5) == 2.5\n",
    },
    {
        "id": "H-06",
        "defect": False,
        "title": "make_adders (late-binding fixed with default arg)",
        "module_src": "def make_adders():\n    return [lambda x, i=i: x + i for i in range(3)]\n",
        "test_src": "from mod import make_adders\n\ndef test_adders():\n    f = make_adders()\n    assert [f[0](0), f[1](0), f[2](0)] == [0, 1, 2]\n",
    },
    {
        "id": "H-07",
        "defect": False,
        "title": "upper_str (returns new string)",
        "module_src": "def upper_str(s):\n    return s.upper()\n",
        "test_src": "from mod import upper_str\n\ndef test_upper():\n    assert upper_str('hi') == 'HI'\n",
    },
    {
        "id": "H-08",
        "defect": False,
        "title": "same_int (== not is)",
        "module_src": "def same_int(a, b):\n    return a == b\n",
        "test_src": "from mod import same_int\n\ndef test_same():\n    assert same_int(int('1000'), 1000) is True\n",
    },
    {
        "id": "H-09",
        "defect": False,
        "title": "remove_neg (list comprehension)",
        "module_src": "def remove_neg(xs):\n    return [x for x in xs if x >= 0]\n",
        "test_src": "from mod import remove_neg\n\ndef test_remove_neg():\n    assert remove_neg([-1, -2, 3]) == [3]\n",
    },
    {
        "id": "H-10",
        "defect": False,
        "title": "total_twice (materialise once)",
        "module_src": "def total_twice(nums):\n    xs = list(nums)\n    return sum(xs), sum(xs)\n",
        "test_src": "from mod import total_twice\n\ndef test_total_twice():\n    assert total_twice([1, 2, 3]) == (6, 6)\n",
    },
    # ── defective (10) ────────────────────────────────────────────────────
    {
        "id": "H-11",
        "defect": True,
        "title": "almost_equal (bug: == float precision)",
        "module_src": "def almost_equal(a, b):\n    return a == b\n",
        "test_src": "from mod import almost_equal\n\ndef test_eq():\n    assert almost_equal(0.1 + 0.2, 0.3) is True\n",
    },
    {
        "id": "H-12",
        "defect": True,
        "title": "add_item (bug: mutable default list)",
        "module_src": "def add_item(item, items=[]):\n    items.append(item)\n    return items\n",
        "test_src": "from mod import add_item\n\ndef test_add_item():\n    assert add_item(1) == [1]\n    assert add_item(2) == [2]\n",
    },
    {
        "id": "H-13",
        "defect": True,
        "title": "sorted_copy (bug: sort() returns None)",
        "module_src": "def sorted_copy(xs):\n    return xs.sort()\n",
        "test_src": "from mod import sorted_copy\n\ndef test_sorted_copy():\n    assert sorted_copy([2, 1]) == [1, 2]\n",
    },
    {
        "id": "H-14",
        "defect": True,
        "title": "round_half_up (bug: banker's rounding)",
        "module_src": "def round_half_up(x):\n    return round(x)\n",
        "test_src": "from mod import round_half_up\n\ndef test_round():\n    assert round_half_up(2.5) == 3\n",
    },
    {
        "id": "H-15",
        "defect": True,
        "title": "half (bug: floor division)",
        "module_src": "def half(n):\n    return n // 2\n",
        "test_src": "from mod import half\n\ndef test_half():\n    assert half(5) == 2.5\n",
    },
    {
        "id": "H-16",
        "defect": True,
        "title": "make_adders (bug: late-binding closure)",
        "module_src": "def make_adders():\n    return [lambda x: x + i for i in range(3)]\n",
        "test_src": "from mod import make_adders\n\ndef test_adders():\n    f = make_adders()\n    assert [f[0](0), f[1](0), f[2](0)] == [0, 1, 2]\n",
    },
    {
        "id": "H-17",
        "defect": True,
        "title": "upper_str (bug: s.upper() result discarded)",
        "module_src": "def upper_str(s):\n    s.upper()\n    return s\n",
        "test_src": "from mod import upper_str\n\ndef test_upper():\n    assert upper_str('hi') == 'HI'\n",
    },
    {
        "id": "H-18",
        "defect": True,
        "title": "same_int (bug: is instead of == for ints)",
        "module_src": "def same_int(a, b):\n    return a is b\n",
        "test_src": "from mod import same_int\n\ndef test_same():\n    assert same_int(int('1000'), 1000) is True\n",
    },
    {
        "id": "H-19",
        "defect": True,
        "title": "remove_neg (bug: remove while iterating)",
        "module_src": (
            "def remove_neg(xs):\n"
            "    for x in xs:\n"
            "        if x < 0:\n"
            "            xs.remove(x)\n"
            "    return xs\n"
        ),
        "test_src": "from mod import remove_neg\n\ndef test_remove_neg():\n    assert remove_neg([-1, -2, 3]) == [3]\n",
    },
    {
        "id": "H-20",
        "defect": True,
        "title": "total_twice (bug: exhausted generator)",
        "module_src": (
            "def total_twice(nums):\n"
            "    it = (x for x in nums)\n"
            "    return sum(it), sum(it)\n"
        ),
        "test_src": "from mod import total_twice\n\ndef test_total_twice():\n    assert total_twice([1, 2, 3]) == (6, 6)\n",
    },
]


def get_tasks() -> list[dict]:
    return TASKS
