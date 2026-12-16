"""内置种子题库：5 个概念 × 3 道变式题，全部经过「答案必须跑通全部用例、模板必须不通过」自检。"""
from __future__ import annotations

from . import grader

CONCEPTS = [
    {
        "key": "refs",
        "name": "变量与对象引用",
        "summary": "赋值不是复制：两个名字可能指向同一个对象。",
        "stage": 1,
    },
    {
        "key": "slicing",
        "name": "切片与索引",
        "summary": "列表和字符串的取值、切片、负索引与步长。",
        "stage": 1,
    },
    {
        "key": "defaults",
        "name": "默认参数求值时机",
        "summary": "默认参数只在函数定义时求值一次，可变默认值会被共享。",
        "stage": 2,
    },
    {
        "key": "scope",
        "name": "作用域与闭包",
        "summary": "闭包记住的是变量本身，而不是定义时的值。",
        "stage": 2,
    },
    {
        "key": "loops",
        "name": "循环与边界",
        "summary": "range、终止条件、双重循环与双指针。",
        "stage": 3,
    },
]

QUESTIONS = [
    # ------------------------------------------------------------------ refs
    {
        "id": "refs-1",
        "concept_key": "refs",
        "kind": "predict",
        "title": "预测：改 b 会影响 a 吗",
        "prompt": (
            "预测下面代码运行后 `print(len(a))` 的输出，把结果写进 `prediction`。\n\n"
            "```python\n"
            "a = [1, 2, 3]\n"
            "b = a\n"
            "b.append(4)\n"
            "print(len(a))\n"
            "```"
        ),
        "starter_code": "prediction = None  # 把答案填在这里（一个整数）\n",
        "tests": [
            {"name": "预测输出", "call": "prediction", "expect": 4},
            {"name": "预测值是整数", "call": "isinstance(prediction, int)", "expect": True, "hidden": True},
        ],
        "hints": [
            "先看 `b = a`：赋值之后，a 和 b 指的是同一个列表，还是两个列表？",
            "关键在 `b.append(4)`：它没有创建新列表，而是在原列表末尾加了一项。",
            "Python 的赋值是「给同一个对象再贴一个名字」，不是复制。`b is a` 会是 True。",
            "所以 a 和 b 看到的是同一个列表，最终是 [1, 2, 3, 4]，长度是 4。",
        ],
        "answer_code": "prediction = 4\n",
    },
    {
        "id": "refs-2",
        "concept_key": "refs",
        "kind": "debug",
        "title": "找 bug：append_twice 改坏了原列表",
        "prompt": (
            "这个函数的本意是「返回把 item 追加两次后的**新**列表，且不修改传入的列表」，"
            "但它会把原列表改掉。修好它，通过所有用例（包括隐藏用例）。"
        ),
        "starter_code": (
            "def append_twice(items, item):\n"
            '    """返回把 item 追加两次后的新列表，不得修改传入的 items。"""\n'
            "    items.append(item)\n"
            "    items.append(item)\n"
            "    return items\n"
        ),
        "tests": [
            {"name": "返回新列表", "call": "append_twice([1], 9)", "expect": [1, 9, 9]},
            {"name": "原列表不变", "call": "(lambda x: (append_twice(x, 9), x))([1])", "expect": [[1, 9, 9], [1]]},
            {"name": "空列表", "call": "append_twice([], 1)", "expect": [1, 1]},
            {"name": "返回的是新对象", "call": "(lambda x: append_twice(x, 0) is x)([1])", "expect": False, "hidden": True},
            {
                "name": "连续两次调用互不影响",
                "call": "(lambda x: (append_twice(x, 1), append_twice(x, 2), x))([5])",
                "expect": [[5, 1, 1], [5, 2, 2], [5]],
                "hidden": True,
            },
        ],
        "hints": [
            "用例「原列表不变」没有通过：说明你在原地修改了调用方传进来的对象。",
            "问题在 `items.append(...)` 这两行：改的是调用方那个列表本身。",
            "先复制出一个新列表再改：`items[:]` 或 `list(items)` 都会得到一个新列表。",
            "`out = list(items)`，再 `out.append(item)` 两次，最后 `return out`。",
        ],
        "answer_code": (
            "def append_twice(items, item):\n"
            "    out = list(items)\n"
            "    out.append(item)\n"
            "    out.append(item)\n"
            "    return out\n"
        ),
    },
    {
        "id": "refs-3",
        "concept_key": "refs",
        "kind": "implement",
        "title": "实现：深拷贝一行再追加",
        "prompt": (
            "实现 `copy_and_add(matrix, row, value)`：返回 `matrix` 的深拷贝，"
            "并在**拷贝中** `row` 这一行的末尾追加 `value`。不得修改原 `matrix` 及其内部的任何行。"
        ),
        "starter_code": (
            "def copy_and_add(matrix, row, value):\n"
            '    """返回 matrix 的深拷贝，并在拷贝的 row 行末尾追加 value；不修改原 matrix。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "基本功能", "call": "copy_and_add([[1], [2]], 0, 9)", "expect": [[1, 9], [2]]},
            {
                "name": "原 matrix 不变",
                "call": "(lambda m: (copy_and_add(m, 0, 9), m))([[1], [2]])",
                "expect": [[[1, 9], [2]], [[1], [2]]],
            },
            {
                "name": "追加到第二行",
                "call": "(lambda m: (copy_and_add(m, 1, 7), m))([[1], [2]])",
                "expect": [[[1], [2, 7]], [[1], [2]]],
                "hidden": True,
            },
            {
                "name": "返回新的外层列表",
                "call": "(lambda m: copy_and_add(m, 0, 1) is m)([[1]])",
                "expect": False,
                "hidden": True,
            },
            {
                "name": "内部的行也被复制",
                "call": "(lambda m: copy_and_add(m, 0, 1)[1] is m[1])([[1], [2]])",
                "expect": False,
                "hidden": True,
            },
        ],
        "hints": [
            "用例「原 matrix 不变」没过：只复制外层列表是不够的。",
            "`list(matrix)` 只复制了「装行的那个列表」，里面的每一行还是同一批对象。",
            "每一行也要复制：`[row[:] for row in matrix]`，或者 `copy.deepcopy(matrix)`。",
            "先做 `out = [r[:] for r in matrix]`，再 `out[row].append(value)`，最后返回 out。",
        ],
        "answer_code": (
            "def copy_and_add(matrix, row, value):\n"
            "    out = [r[:] for r in matrix]\n"
            "    out[row].append(value)\n"
            "    return out\n"
        ),
    },
    # --------------------------------------------------------------- slicing
    {
        "id": "slicing-1",
        "concept_key": "slicing",
        "kind": "predict",
        "title": "预测：带步长的切片",
        "prompt": (
            "预测下面代码的输出，把字符串结果写进 `prediction`（例如 `\"ace\"`）。\n\n"
            "```python\n"
            's = "abcdef"\n'
            "print(s[1:5:2])\n"
            "```"
        ),
        "starter_code": 'prediction = None  # 把答案填在这里（一个字符串）\n',
        "tests": [
            {"name": "预测输出", "call": "prediction", "expect": "bd"},
            {"name": "预测值是字符串", "call": "isinstance(prediction, str)", "expect": True, "hidden": True},
        ],
        "hints": [
            "切片是 `s[起点:终点:步长]`：这里起点 1、终点 5、步长 2。",
            "终点 5 本身不包含在内，所以候选索引是 1、2、3、4。",
            "从 1 开始每次加 2：取到的索引是 1 和 3，对应 'b' 和 'd'。",
            "拼起来是 \"bd\"。",
        ],
        "answer_code": 'prediction = "bd"\n',
    },
    {
        "id": "slicing-2",
        "concept_key": "slicing",
        "kind": "implement",
        "title": "实现：循环左移",
        "prompt": (
            "实现 `rotate_left(xs, k)`：返回把列表 `xs` 向左循环移动 `k` 位后的**新**列表；"
            "`k` 可以是 0、等于长度或大于长度。不得修改 `xs`。"
        ),
        "starter_code": (
            "def rotate_left(xs, k):\n"
            '    """返回把 xs 向左循环移动 k 位后的新列表；不修改 xs。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "左移 1 位", "call": "rotate_left([1, 2, 3, 4], 1)", "expect": [2, 3, 4, 1]},
            {"name": "k 为 0", "call": "rotate_left([1, 2, 3], 0)", "expect": [1, 2, 3]},
            {"name": "k 大于长度", "call": "rotate_left([1, 2], 5)", "expect": [2, 1]},
            {
                "name": "原列表不变",
                "call": "(lambda x: (rotate_left(x, 1), x))([1, 2, 3])",
                "expect": [[2, 3, 1], [1, 2, 3]],
                "hidden": True,
            },
            {"name": "空列表", "call": "rotate_left([], 3)", "expect": [], "hidden": True},
            {"name": "k 等于长度", "call": "rotate_left([1, 2, 3], 3)", "expect": [1, 2, 3], "hidden": True},
        ],
        "hints": [
            "先把 k 化成有效范围：移动 len(xs) 位等于没动。",
            "当 k 大于列表长度时，`k % len(xs)` 才是真正的位移量。",
            "左移 k 位 = 切片 `xs[k:]` 接上 `xs[:k]`。",
            "先处理空列表，再 `k %= len(xs)`，最后 `return xs[k:] + xs[:k]`。",
        ],
        "answer_code": (
            "def rotate_left(xs, k):\n"
            "    n = len(xs)\n"
            "    if n == 0:\n"
            "        return []\n"
            "    k %= n\n"
            "    return xs[k:] + xs[:k]\n"
        ),
    },
    {
        "id": "slicing-3",
        "concept_key": "slicing",
        "kind": "debug",
        "title": "找 bug：最后 n 个元素",
        "prompt": (
            "`last_n(xs, n)` 应该返回列表的最后 n 个元素，n 超过长度时返回全部。"
            "现在有一个边界情况会出错，找出来并修好它。"
        ),
        "starter_code": (
            "def last_n(xs, n):\n"
            '    """返回最后 n 个元素；n 超过长度时返回全部。"""\n'
            "    return xs[-n:]\n"
        ),
        "tests": [
            {"name": "n 为 0", "call": "last_n([1, 2, 3], 0)", "expect": []},
            {"name": "取最后 2 个", "call": "last_n([1, 2, 3], 2)", "expect": [2, 3]},
            {"name": "n 超过长度", "call": "last_n([1, 2], 5)", "expect": [1, 2]},
            {"name": "空列表", "call": "last_n([], 2)", "expect": [], "hidden": True},
        ],
        "hints": [
            "哪个输入会出问题？试试 n = 0。",
            "`xs[-0:]` 等于 `xs[0:]`，也就是整个列表——这是负零带来的坑。",
            "当 n <= 0 时应该返回空列表，其它情况才用 `xs[-n:]`。",
            "`return xs[-n:] if n > 0 else []`。",
        ],
        "answer_code": (
            "def last_n(xs, n):\n"
            "    return xs[-n:] if n > 0 else []\n"
        ),
    },
    # -------------------------------------------------------------- defaults
    {
        "id": "defaults-1",
        "concept_key": "defaults",
        "kind": "predict",
        "title": "预测：默认参数记住了什么",
        "prompt": (
            "预测下面代码 `print(r)` 的输出，用 Python 字面量写进 `prediction`（例如 `[1, 2]`）。\n\n"
            "```python\n"
            "def add(x, bag=[]):\n"
            "    bag.append(x)\n"
            "    return bag\n\n"
            "add(1)\n"
            "r = add(2)\n"
            "print(r)\n"
            "```"
        ),
        "starter_code": "prediction = None  # 把答案填在这里（用 Python 字面量，如 [1, 2]）\n",
        "tests": [
            {"name": "预测输出", "call": "prediction", "expect": [1, 2]},
            {"name": "预测值是列表", "call": "isinstance(prediction, list)", "expect": True, "hidden": True},
        ],
        "hints": [
            "两次调用都没有传 bag，那 bag 用的是哪个列表？",
            "默认参数 `bag=[]` 只在函数定义时创建一次，两次调用共用同一个列表。",
            "第一次 `add(1)` 把它变成 [1]；第二次 `add(2)` 是在同一个列表上追加 2。",
            "所以 print 出来是 [1, 2]。",
        ],
        "answer_code": "prediction = [1, 2]\n",
    },
    {
        "id": "defaults-2",
        "concept_key": "defaults",
        "kind": "debug",
        "title": "找 bug：collect 串数据",
        "prompt": "`collect(item)` 本应每次调用都返回一个只含本次 item 的新列表，但连续调用时数据会串。修好它。",
        "starter_code": (
            "def collect(item, bucket=[]):\n"
            '    """每次调用都返回一个只含本次 item 的新列表。"""\n'
            "    bucket.append(item)\n"
            "    return bucket\n"
        ),
        "tests": [
            {"name": "连续两次调用互不影响", "call": "(lambda: (collect(1), collect(2)))()", "expect": [[1], [2]]},
            {"name": "单次调用", "call": "collect(5)", "expect": [5]},
            {"name": "连续三次调用", "call": "(lambda: (collect(1), collect(2), collect(3)))()", "expect": [[1], [2], [3]], "hidden": True},
            {
                "name": "显式传入 bucket 时使用它",
                "call": "(lambda b: (collect(9, b), b))([0])",
                "expect": [[0, 9], [0, 9]],
                "hidden": True,
            },
        ],
        "hints": [
            "连续调用两次，第二次的返回值里还带着第一次的元素。",
            "默认值 `bucket=[]` 是函数定义时创建的同一个列表，一直被共用。",
            "把默认值改成 None，在函数体里判断：是 None 才新建列表。",
            "签名改成 `def collect(item, bucket=None):`，函数开头 `if bucket is None: bucket = []`。",
        ],
        "answer_code": (
            "def collect(item, bucket=None):\n"
            "    if bucket is None:\n"
            "        bucket = []\n"
            "    bucket.append(item)\n"
            "    return bucket\n"
        ),
    },
    {
        "id": "defaults-3",
        "concept_key": "defaults",
        "kind": "implement",
        "title": "实现：带默认值的选项合并",
        "prompt": (
            "实现 `parse_options(options=None)`：返回默认值 `{\"verbose\": False, \"retries\": 3}` "
            "与 `options` 合并后的**新**字典（`options` 的键覆盖默认值）。要求：不修改传入的 dict；"
            "`options` 为 None 时返回默认值的副本；多次调用之间不能互相污染。"
        ),
        "starter_code": (
            "def parse_options(options=None):\n"
            '    """返回默认值与 options 合并后的新字典。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "不传参数", "call": "parse_options()", "expect": {"verbose": False, "retries": 3}},
            {"name": "覆盖一个键", "call": "parse_options({'verbose': True})", "expect": {"verbose": True, "retries": 3}},
            {
                "name": "多次调用互不污染",
                "call": "(lambda: (parse_options({'verbose': True}), parse_options()))()",
                "expect": [{"verbose": True, "retries": 3}, {"verbose": False, "retries": 3}],
            },
            {
                "name": "不修改传入的 dict",
                "call": "(lambda d: (parse_options(d), d))({'retries': 9})",
                "expect": [{"verbose": False, "retries": 9}, {"retries": 9}],
                "hidden": True,
            },
            {
                "name": "每次返回新的字典",
                "call": "(lambda a, b: a is not b)(parse_options(), parse_options())",
                "expect": True,
                "hidden": True,
            },
        ],
        "hints": [
            "默认值不要写成函数签名里的字典（别写 `options={}`），否则会被共享。",
            "在函数体内新建结果 dict，再把传入的 options 合并进去。",
            "`result = {\"verbose\": False, \"retries\": 3}`，然后 `if options: result.update(options)`。",
            "最后 `return result`——每次调用都是新字典，也不会改到调用方的 dict。",
        ],
        "answer_code": (
            "def parse_options(options=None):\n"
            "    result = {\"verbose\": False, \"retries\": 3}\n"
            "    if options:\n"
            "        result.update(options)\n"
            "    return result\n"
        ),
    },
    # ----------------------------------------------------------------- scope
    {
        "id": "scope-1",
        "concept_key": "scope",
        "kind": "predict",
        "title": "预测：闭包看见的是哪个 x",
        "prompt": (
            "预测下面代码的输出，把结果写进 `prediction`。\n\n"
            "```python\n"
            "x = 1\n"
            "def f():\n"
            "    x = 2\n"
            "    def g():\n"
            "        return x\n"
            "    return g\n\n"
            "print(f()())\n"
            "```"
        ),
        "starter_code": "prediction = None  # 把答案填在这里（一个整数）\n",
        "tests": [
            {"name": "预测输出", "call": "prediction", "expect": 2},
            {"name": "预测值是整数", "call": "isinstance(prediction, int)", "expect": True, "hidden": True},
        ],
        "hints": [
            "`f()()` 调用了两层：`f()` 返回函数 `g`，再调用 `g`。",
            "`g` 里面没有给 x 赋值，它会去外层找 x——是 f 里的 x，不是全局的 x。",
            "f 里的 `x = 2` 就是 g 闭包捕获的那个 x。",
            "所以结果是 2。",
        ],
        "answer_code": "prediction = 2\n",
    },
    {
        "id": "scope-2",
        "concept_key": "scope",
        "kind": "debug",
        "title": "找 bug：三个函数都乘以 3",
        "prompt": "下面函数应该返回 3 个函数：第 i 个把输入乘以 i（i 依次为 1、2、3）。现在三个函数算出来都一样，修好它。",
        "starter_code": (
            "def make_multipliers():\n"
            '    """返回 3 个函数，第 i 个把输入乘以 i（i 依次为 1, 2, 3）。"""\n'
            "    funcs = []\n"
            "    for i in [1, 2, 3]:\n"
            "        funcs.append(lambda x: x * i)\n"
            "    return funcs\n"
        ),
        "tests": [
            {"name": "分别乘以 1/2/3", "call": "[fn(10) for fn in make_multipliers()]", "expect": [10, 20, 30]},
            {"name": "返回 3 个函数", "call": "len(make_multipliers())", "expect": 3},
            {"name": "输入为 0", "call": "[fn(0) for fn in make_multipliers()]", "expect": [0, 0, 0], "hidden": True},
            {"name": "输入为 2", "call": "[fn(2) for fn in make_multipliers()]", "expect": [2, 4, 6], "hidden": True},
        ],
        "hints": [
            "三个函数的调用结果都是 9——它们都用了循环结束后的 i。",
            "lambda 里的 i 是运行时去外层变量里查，循环结束后 i 已经是 3。",
            "要在定义时就把当前值绑住：用默认参数 `lambda x, i=i: x * i`。",
            "把那一行改成 `funcs.append(lambda x, i=i: x * i)`。",
        ],
        "answer_code": (
            "def make_multipliers():\n"
            "    funcs = []\n"
            "    for i in [1, 2, 3]:\n"
            "        funcs.append(lambda x, i=i: x * i)\n"
            "    return funcs\n"
        ),
    },
    {
        "id": "scope-3",
        "concept_key": "scope",
        "kind": "implement",
        "title": "实现：计数器工厂",
        "prompt": (
            "实现 `make_counter(start=0, step=1)`：返回一个函数 `counter()`，每次调用返回下一个值"
            "（第一次返回 `start`，之后每次加 `step`）。不同 `counter` 之间互不影响。"
        ),
        "starter_code": (
            "def make_counter(start=0, step=1):\n"
            '    """返回 counter()：每次调用返回下一个值，不同 counter 互不影响。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "默认从 0 开始", "call": "(lambda c: [c(), c(), c()])(make_counter())", "expect": [0, 1, 2]},
            {"name": "自定义起点和步长", "call": "(lambda c: [c(), c()])(make_counter(10, 5))", "expect": [10, 15]},
            {
                "name": "不同 counter 互不影响",
                "call": "(lambda a, b: [a(), a(), b()])(make_counter(), make_counter(100))",
                "expect": [0, 1, 100],
            },
            {"name": "负起点", "call": "(lambda c: [c(), c()])(make_counter(-2, 2))", "expect": [-2, 0], "hidden": True},
            {
                "name": "同参数的两个 counter 独立",
                "call": "(lambda a, b: [a(), b(), a()])(make_counter(), make_counter())",
                "expect": [0, 0, 1],
                "hidden": True,
            },
        ],
        "hints": [
            "计数器要「记住」当前值，所以返回值应该是函数，不是数字。",
            "在外层函数里放一个变量保存状态，内层函数用 `nonlocal` 修改它。",
            "`value = start`，内层 `counter()` 先记下 `cur = value`，再 `value += step`，返回 cur。",
            "每次调用 make_counter 都会得到一份新的 `value`，所以不同计数器互不影响。",
        ],
        "answer_code": (
            "def make_counter(start=0, step=1):\n"
            "    value = start\n"
            "    def counter():\n"
            "        nonlocal value\n"
            "        cur = value\n"
            "        value += step\n"
            "        return cur\n"
            "    return counter\n"
        ),
    },
    # ----------------------------------------------------------------- loops
    {
        "id": "loops-1",
        "concept_key": "loops",
        "kind": "predict",
        "title": "预测：双重循环跑了几次",
        "prompt": (
            "预测下面代码的输出，把结果写进 `prediction`。\n\n"
            "```python\n"
            "total = 0\n"
            "for i in range(3):\n"
            "    for j in range(i):\n"
            "        total += 1\n"
            "print(total)\n"
            "```"
        ),
        "starter_code": "prediction = None  # 把答案填在这里（一个整数）\n",
        "tests": [
            {"name": "预测输出", "call": "prediction", "expect": 3},
            {"name": "预测值是整数", "call": "isinstance(prediction, int)", "expect": True, "hidden": True},
        ],
        "hints": [
            "外层 i 依次取 0、1、2，内层循环每次跑几次？",
            "`range(0)` 是空；`range(1)` 跑 1 次；`range(2)` 跑 2 次。",
            "总计 0 + 1 + 2 = 3。",
            "所以 total 是 3。",
        ],
        "answer_code": "prediction = 3\n",
    },
    {
        "id": "loops-2",
        "concept_key": "loops",
        "kind": "debug",
        "title": "找 bug：两数之和用了同一个下标",
        "prompt": (
            "`find_pair(nums, target)` 应该返回第一个满足 `nums[i] + nums[j] == target` 的下标对 `(i, j)`，"
            "要求 `i < j`；不存在返回 None。现在某些输入会返回错误的下标对，找出来并修好。"
        ),
        "starter_code": (
            "def find_pair(nums, target):\n"
            '    """返回第一个满足 nums[i] + nums[j] == target 的 (i, j)，要求 i < j；没有则返回 None。"""\n'
            "    for i in range(len(nums)):\n"
            "        for j in range(len(nums)):\n"
            "            if nums[i] + nums[j] == target:\n"
            "                return (i, j)\n"
            "    return None\n"
        ),
        "tests": [
            {"name": "普通情况", "call": "find_pair([2, 7, 11, 15], 9)", "expect": [0, 1]},
            {"name": "相同元素不能重复用", "call": "find_pair([3, 3], 6)", "expect": [0, 1]},
            {"name": "没有答案", "call": "find_pair([1, 2], 10)", "expect": None},
            {"name": "靠后的下标对", "call": "find_pair([1, 2, 3, 4], 7)", "expect": [2, 3], "hidden": True},
            {"name": "单个元素", "call": "find_pair([5], 10)", "expect": None, "hidden": True},
        ],
        "hints": [
            "对比一下 `find_pair([3, 3], 6)`：期望 (0, 1)，你返回了什么？",
            "内层循环也从 0 开始，于是 i == j 时同一个元素被用了两次。",
            "除了排除 i == j，还要保证返回顺序是 i < j——让内层从 i+1 开始最简单。",
            "把内层循环改成 `for j in range(i + 1, len(nums)):`。",
        ],
        "answer_code": (
            "def find_pair(nums, target):\n"
            "    for i in range(len(nums)):\n"
            "        for j in range(i + 1, len(nums)):\n"
            "            if nums[i] + nums[j] == target:\n"
            "                return (i, j)\n"
            "    return None\n"
        ),
    },
    {
        "id": "loops-3",
        "concept_key": "loops",
        "kind": "implement",
        "title": "实现：有序列表原地去重",
        "prompt": (
            "实现 `dedup(nums)`：`nums` 是已排序列表。**原地**去重（不要用 set、不要返回新列表），"
            "返回去重后的长度；去重后的元素按原顺序排在列表前部。"
        ),
        "starter_code": (
            "def dedup(nums):\n"
            '    """原地去重已排序列表，返回去重后的长度。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "基本去重", "call": "(lambda xs: (lambda n: [n, xs[:n]])(dedup(xs)))([1, 1, 2, 2, 3])", "expect": [3, [1, 2, 3]]},
            {"name": "空列表", "call": "(lambda xs: (lambda n: [n, xs[:n]])(dedup(xs)))([])", "expect": [0, []]},
            {"name": "本来就无重复", "call": "(lambda xs: (lambda n: [n, xs[:n]])(dedup(xs)))([1, 2, 3])", "expect": [3, [1, 2, 3]]},
            {"name": "全是重复", "call": "(lambda xs: (lambda n: [n, xs[:n]])(dedup(xs)))([1, 1, 1, 1])", "expect": [1, [1]], "hidden": True},
            {
                "name": "混合重复",
                "call": "(lambda xs: (lambda n: [n, xs[:n]])(dedup(xs)))([1, 1, 2, 3, 3, 3, 5])",
                "expect": [4, [1, 2, 3, 5]],
                "hidden": True,
            },
        ],
        "hints": [
            "返回值是长度，而且要「原地」改列表——不能中途 return 一个新列表。",
            "用慢指针 k 指向下一个不重复元素的写入位置，快指针遍历整个列表。",
            "第一个元素直接保留（k 从 1 开始）；遇到和 `nums[k - 1]` 不同的元素就写到 k 处并把 k 加一。",
            "遍历结束后返回 k；末尾多余的元素不用清理。",
        ],
        "answer_code": (
            "def dedup(nums):\n"
            "    if not nums:\n"
            "        return 0\n"
            "    k = 1\n"
            "    for i in range(1, len(nums)):\n"
            "        if nums[i] != nums[k - 1]:\n"
            "            nums[k] = nums[i]\n"
            "            k += 1\n"
            "    return k\n"
        ),
    },
]


def validate_question(q: dict) -> tuple[bool, str]:
    """自检：答案必须通过全部用例，模板必须不通过。题目自检通过才允许进题库。"""
    if not q.get("tests"):
        return False, "缺少测试用例"
    if not q.get("answer_code", "").strip():
        return False, "缺少参考答案"
    res = grader.grade(q, q["answer_code"])
    if res["status"] != "passed":
        return False, f"参考答案未通过：{res['message']} {res.get('cases')}"
    res_starter = grader.grade(q, q["starter_code"])
    if res_starter["status"] == "passed":
        return False, "初始模板直接就能通过，题目太简单"
    return True, "ok"


#: 种子题库版本。改了 CONCEPTS / QUESTIONS 就把它 +1，下次启动会重新自检并覆盖内置题。
SEED_VERSION = "1"


def seed(store, force: bool = False) -> dict:
    """把内置概念与题目写入 store 并自检。

    首次运行或种子版本变化时会逐题执行自检（每道题要起两个子进程，约 3-5 秒）；
    版本一致时直接跳过，保证重启秒开。
    """
    for c in CONCEPTS:
        store.upsert_concept(c["key"], c["name"], c["summary"], c["stage"])
    if not force and store.get_setting("seed_version") == SEED_VERSION and store.question_count() > 0:
        return {"checked": 0, "failed": [], "skipped": True}
    checked, failed = 0, []
    for q in QUESTIONS:
        store.upsert_question(q)
        ok, msg = validate_question(q)
        checked += 1
        if not ok:
            failed.append({"id": q["id"], "error": msg})
    if not failed:
        store.set_setting("seed_version", SEED_VERSION)
    return {"checked": checked, "failed": failed}
