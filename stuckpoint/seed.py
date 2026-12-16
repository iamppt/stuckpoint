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
    {
        "key": "js-array",
        "name": "JavaScript · 数组与对象",
        "summary": "filter / map / reduce 与对象计数，把 Python 习惯迁移到 JS。",
        "stage": 4,
    },
    {
        "key": "proj-score",
        "name": "项目 · 命令行成绩单",
        "summary": "三个里程碑：平均分 → 排名 → 按格式输出成绩单。",
        "stage": 5,
        "is_project": 1,
    },
    {
        "key": "proj-stock",
        "name": "项目 · 迷你库存账本",
        "summary": "三个里程碑：入库（不改原数据）→ 库存总价 → 低库存预警。",
        "stage": 5,
        "is_project": 1,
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
    # ------------------------------------------------------------ javascript
    {
        "id": "js-1",
        "concept_key": "js-array",
        "kind": "predict",
        "title": "预测：filter 接 map 得到什么",
        "prompt": (
            "预测下面代码在浏览器控制台打印的结果，把值写进 `prediction`（用 JSON 写法，如 `[20, 40]`）。\n\n"
            "```js\n"
            "const nums = [1, 2, 3, 4];\n"
            "const out = nums.filter((n) => n % 2 === 0).map((n) => n * 10);\n"
            "console.log(out);\n"
            "```"
        ),
        "starter_code": "let prediction = null; // 把答案填在这里（一个数组）\n",
        "lang": "javascript",
        "tests": [
            {"name": "预测输出", "call": "prediction", "expect": [20, 40]},
            {"name": "预测值是数组", "call": "Array.isArray(prediction)", "expect": True, "hidden": True},
        ],
        "hints": [
            "先看 filter：它留下满足条件的元素，原数组不会被修改。",
            "filter 之后剩下偶数 2 和 4；接着 map 把每个元素乘以 10。",
            "JS 的 % 和 Python 一样：n % 2 === 0 就是偶数。",
            "所以结果是 [20, 40]。",
        ],
        "answer_code": "let prediction = [20, 40];\n",
    },
    {
        "id": "js-2",
        "concept_key": "js-array",
        "kind": "implement",
        "title": "实现：正数求和",
        "prompt": "实现 `sumPositive(arr)`：返回数组里所有**大于 0** 的数之和；没有正数时返回 0。",
        "starter_code": (
            "function sumPositive(arr) {\n"
            "  // 返回 arr 中所有正数之和\n"
            "}\n"
        ),
        "lang": "javascript",
        "tests": [
            {"name": "有正有负", "call": "sumPositive([1, -2, 3])", "expect": 4},
            {"name": "空数组", "call": "sumPositive([])", "expect": 0},
            {"name": "全是负数", "call": "sumPositive([-1, -2])", "expect": 0, "hidden": True},
            {"name": "小数", "call": "sumPositive([1.5, 2])", "expect": 3.5, "hidden": True},
        ],
        "hints": [
            "先用过滤把正数挑出来，再把它们加起来。",
            "`arr.filter((n) => n > 0)` 得到正数数组。",
            "求和用 reduce，并且要带初始值 0：`reduce((s, n) => s + n, 0)`。",
            "`return arr.filter((n) => n > 0).reduce((s, n) => s + n, 0);`",
        ],
        "answer_code": (
            "function sumPositive(arr) {\n"
            "  return arr.filter((n) => n > 0).reduce((s, n) => s + n, 0);\n"
            "}\n"
        ),
    },
    {
        "id": "js-3",
        "concept_key": "js-array",
        "kind": "implement",
        "title": "实现：按规则计数成对象",
        "prompt": (
            "实现 `countBy(arr, keyFn)`：对数组里每个元素调用 `keyFn` 得到一个键，"
            "返回一个对象，记录每个键出现了多少次。例如 `countBy(['a','a','b'], s => s)` 返回 `{a: 2, b: 1}`。"
        ),
        "starter_code": (
            "function countBy(arr, keyFn) {\n"
            "  // 返回 { 键: 出现次数 }\n"
            "}\n"
        ),
        "lang": "javascript",
        "tests": [
            {"name": "奇偶计数", "call": "countBy([1, 2, 3, 4], (n) => (n % 2 === 0 ? 'even' : 'odd'))", "expect": {"odd": 2, "even": 2}},
            {"name": "单元素", "call": "countBy(['a'], (s) => s)", "expect": {"a": 1}},
            {"name": "空数组返回空对象", "call": "countBy([], (x) => x)", "expect": {}, "hidden": True},
            {"name": "数字键会变成字符串", "call": "countBy(['a', 'bb', 'c'], (s) => s.length)", "expect": {"1": 2, "2": 1}, "hidden": True},
        ],
        "hints": [
            "遍历数组，每次把结果累加进一个对象里。",
            "用 reduce，初始值给 `{}`。",
            "JS 里对象的键如果不存在是 undefined，可以写 `acc[k] = (acc[k] || 0) + 1`。",
            "`return arr.reduce((acc, item) => { const k = keyFn(item); acc[k] = (acc[k] || 0) + 1; return acc; }, {});`",
        ],
        "answer_code": (
            "function countBy(arr, keyFn) {\n"
            "  return arr.reduce((acc, item) => {\n"
            "    const k = keyFn(item);\n"
            "    acc[k] = (acc[k] || 0) + 1;\n"
            "    return acc;\n"
            "  }, {});\n"
            "}\n"
        ),
    },
    # ------------------------------------------------------------ proj-score
    {
        "id": "proj-score-1",
        "concept_key": "proj-score",
        "kind": "implement",
        "title": "里程碑 1 · 平均分",
        "prompt": (
            "项目「命令行成绩单」第一步：实现 `average(scores)`，返回分数列表的平均值；"
            "空列表返回 `0.0`。"
        ),
        "starter_code": (
            "def average(scores):\n"
            '    """返回平均分；空列表返回 0.0。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "三门课", "call": "average([90, 80, 70])", "expect": 80.0},
            {"name": "空列表", "call": "average([])", "expect": 0.0},
            {"name": "单个分数", "call": "average([100])", "expect": 100.0},
            {"name": "小数结果", "call": "average([1, 2])", "expect": 1.5, "hidden": True},
            {"name": "全零", "call": "average([0, 0])", "expect": 0.0, "hidden": True},
        ],
        "hints": [
            "空列表不能直接除以 len，否则会 ZeroDivisionError。",
            "先判断 `if not scores:` 返回 0.0。",
            "平均值 = 总和 / 个数：`sum(scores) / len(scores)`。",
            "`return sum(scores) / len(scores) if scores else 0.0`",
        ],
        "answer_code": (
            "def average(scores):\n"
            "    return sum(scores) / len(scores) if scores else 0.0\n"
        ),
    },
    {
        "id": "proj-score-2",
        "concept_key": "proj-score",
        "kind": "implement",
        "title": "里程碑 2 · 排名",
        "prompt": (
            "第二步：实现 `rank(records)`。`records` 是 `[(姓名, 分数), ...]`，返回按分数从高到低排列的姓名列表；"
            "分数相同时按姓名升序（字母序）。"
        ),
        "starter_code": (
            "def average(scores):\n"
            "    return sum(scores) / len(scores) if scores else 0.0\n"
            "\n"
            "\n"
            "def rank(records):\n"
            '    """返回按分数从高到低的姓名列表；同分按姓名升序。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "按分数排序", "call": "rank([('张三', 90), ('李四', 85)])", "expect": ["张三", "李四"]},
            {"name": "同分按姓名", "call": "rank([('b', 80), ('a', 80)])", "expect": ["a", "b"]},
            {"name": "三人混合", "call": "rank([('c', 70), ('a', 90), ('b', 90)])", "expect": ["a", "b", "c"]},
            {"name": "空列表", "call": "rank([])", "expect": [], "hidden": True},
            {"name": "含零分和负分", "call": "rank([('x', 0), ('y', -1)])", "expect": ["x", "y"], "hidden": True},
        ],
        "hints": [
            "排序要用 sorted，key 不能只给分数，因为同分还要看姓名。",
            "分数的降序可以用 `-r[1]` 实现，姓名的升序直接 `r[0]`。",
            "key 返回一个元组：`key=lambda r: (-r[1], r[0])`。",
            "`return [name for name, score in sorted(records, key=lambda r: (-r[1], r[0]))]`",
        ],
        "answer_code": (
            "def average(scores):\n"
            "    return sum(scores) / len(scores) if scores else 0.0\n"
            "\n"
            "\n"
            "def rank(records):\n"
            "    return [name for name, score in sorted(records, key=lambda r: (-r[1], r[0]))]\n"
        ),
    },
    {
        "id": "proj-score-3",
        "concept_key": "proj-score",
        "kind": "implement",
        "title": "里程碑 3 · 验收：输出成绩单",
        "prompt": (
            "最后一步（验收）：实现 `report(records)`，返回多行文本：\n\n"
            "- 第一行：`共{n}人 平均{平均分:.1f}`\n"
            "- 之后每行：`{名次}. {姓名} {分数}`，名次从 1 开始，顺序与 `rank` 一致\n"
            "- 空列表只返回第一行：`共0人 平均0.0`\n\n"
            "`average` 和 `rank` 已经写好，直接调用即可。"
        ),
        "starter_code": (
            "def average(scores):\n"
            "    return sum(scores) / len(scores) if scores else 0.0\n"
            "\n"
            "\n"
            "def rank(records):\n"
            "    return [name for name, score in sorted(records, key=lambda r: (-r[1], r[0]))]\n"
            "\n"
            "\n"
            "def report(records):\n"
            '    """返回多行成绩单文本。"""\n'
            "    pass\n"
        ),
        "tests": [
            {
                "name": "三人成绩单",
                "call": "report([('张三', 90), ('李四', 85), ('王五', 80)])",
                "expect": "共3人 平均85.0\n1. 张三 90\n2. 李四 85\n3. 王五 80",
            },
            {
                "name": "同分按姓名",
                "call": "report([('a', 100), ('b', 100)])",
                "expect": "共2人 平均100.0\n1. a 100\n2. b 100",
            },
            {"name": "空列表", "call": "report([])", "expect": "共0人 平均0.0", "hidden": True},
            {"name": "单人", "call": "report([('x', 50)])", "expect": "共1人 平均50.0\n1. x 50", "hidden": True},
        ],
        "hints": [
            "先把第一行拼好，再按 rank 的顺序追加每个人的行，最后用 `\\n` 连接。",
            "`average([s for _, s in records])` 或者 `sum(s for _, s in records) / len(records)`。",
            "空列表要单独处理：直接返回 `共0人 平均0.0`，否则会除以 0。",
            "`lines = [f'共{len(records)}人 平均{avg:.1f}']`，再用 `enumerate(rank(records), 1)` 追加；注意 rank 只返回姓名，分数要用 `dict(records)[name]` 查。",
        ],
        "answer_code": (
            "def average(scores):\n"
            "    return sum(scores) / len(scores) if scores else 0.0\n"
            "\n"
            "\n"
            "def rank(records):\n"
            "    return [name for name, score in sorted(records, key=lambda r: (-r[1], r[0]))]\n"
            "\n"
            "\n"
            "def report(records):\n"
            "    if not records:\n"
            "        return '共0人 平均0.0'\n"
            "    avg = average([s for _, s in records])\n"
            "    score_of = dict(records)\n"
            "    lines = [f'共{len(records)}人 平均{avg:.1f}']\n"
            "    for i, name in enumerate(rank(records), 1):\n"
            "        lines.append(f'{i}. {name} {score_of[name]}')\n"
            "    return '\\n'.join(lines)\n"
        ),
    },
    # ------------------------------------------------------------ proj-stock
    {
        "id": "proj-stock-1",
        "concept_key": "proj-stock",
        "kind": "implement",
        "title": "里程碑 1 · 入库",
        "prompt": (
            "项目「迷你库存账本」第一步：实现 `add_stock(stock, name, qty)`：返回一个**新**的库存字典"
            "（`名称 -> 数量`），不修改传入的 `stock`；`name` 已存在则数量累加；"
            "`qty <= 0` 时不增加，原样返回一份拷贝。"
        ),
        "starter_code": (
            "def add_stock(stock, name, qty):\n"
            '    """返回新的库存字典；不修改传入的 stock。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "放入新物品", "call": "add_stock({}, 'apple', 3)", "expect": {"apple": 3}},
            {
                "name": "已有物品累加且不改原值",
                "call": "(lambda s: (add_stock(s, 'a', 2), s))({'a': 1})",
                "expect": [{"a": 3}, {"a": 1}],
            },
            {"name": "数量为 0 不变", "call": "add_stock({'a': 1}, 'a', 0)", "expect": {"a": 1}},
            {"name": "负数不变", "call": "add_stock({'a': 1}, 'a', -5)", "expect": {"a": 1}, "hidden": True},
            {"name": "不同物品", "call": "add_stock({'a': 1}, 'b', 2)", "expect": {"a": 1, "b": 2}, "hidden": True},
            {"name": "返回的是新对象", "call": "(lambda s: add_stock(s, 'a', 1) is s)({})", "expect": False, "hidden": True},
        ],
        "hints": [
            "先复制一份 stock，别在原字典上改。",
            "`out = dict(stock)` 得到新字典。",
            "qty > 0 时才更新：`out[name] = out.get(name, 0) + qty`。",
            "qty <= 0 时直接返回 `out` 的拷贝即可。",
        ],
        "answer_code": (
            "def add_stock(stock, name, qty):\n"
            "    out = dict(stock)\n"
            "    if qty > 0:\n"
            "        out[name] = out.get(name, 0) + qty\n"
            "    return out\n"
        ),
    },
    {
        "id": "proj-stock-2",
        "concept_key": "proj-stock",
        "kind": "implement",
        "title": "里程碑 2 · 库存总价",
        "prompt": (
            "第二步：实现 `total_value(stock, prices)`。`stock` 是 `{名称: 数量}`，`prices` 是 `{名称: 单价}`，"
            "返回总价值（数量 × 单价 求和）；`prices` 里没有的名称按 0 算。不修改传入的字典。"
        ),
        "starter_code": (
            "def add_stock(stock, name, qty):\n"
            "    out = dict(stock)\n"
            "    if qty > 0:\n"
            "        out[name] = out.get(name, 0) + qty\n"
            "    return out\n"
            "\n"
            "\n"
            "def total_value(stock, prices):\n"
            '    """返回库存总价值；缺少价格的按 0。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "两件物品", "call": "total_value({'a': 2, 'b': 3}, {'a': 10, 'b': 2})", "expect": 26},
            {"name": "缺价格", "call": "total_value({'a': 1}, {})", "expect": 0},
            {"name": "空库存", "call": "total_value({}, {})", "expect": 0, "hidden": True},
            {"name": "小数单价", "call": "total_value({'a': 2}, {'a': 1.5})", "expect": 3.0, "hidden": True},
        ],
        "hints": [
            "遍历 stock 里的每一项，(名称, 数量)。",
            "价格用 `prices.get(name, 0)`，取不到就当 0。",
            "把所有 `qty * prices.get(name, 0)` 加起来就行。",
            "`return sum(qty * prices.get(name, 0) for name, qty in stock.items())`",
        ],
        "answer_code": (
            "def add_stock(stock, name, qty):\n"
            "    out = dict(stock)\n"
            "    if qty > 0:\n"
            "        out[name] = out.get(name, 0) + qty\n"
            "    return out\n"
            "\n"
            "\n"
            "def total_value(stock, prices):\n"
            "    return sum(qty * prices.get(name, 0) for name, qty in stock.items())\n"
        ),
    },
    {
        "id": "proj-stock-3",
        "concept_key": "proj-stock",
        "kind": "implement",
        "title": "里程碑 3 · 验收：低库存预警",
        "prompt": (
            "最后一步（验收）：实现 `low_stock_report(stock, threshold)`："
            "返回库存数量 `<= threshold` 的所有条目，按名称字母序，每行 `名称: 数量`，行之间用 `\\n` 连接；"
            "没有符合条件的条目返回空字符串 `\"\"`。"
        ),
        "starter_code": (
            "def add_stock(stock, name, qty):\n"
            "    out = dict(stock)\n"
            "    if qty > 0:\n"
            "        out[name] = out.get(name, 0) + qty\n"
            "    return out\n"
            "\n"
            "\n"
            "def total_value(stock, prices):\n"
            "    return sum(qty * prices.get(name, 0) for name, qty in stock.items())\n"
            "\n"
            "\n"
            "def low_stock_report(stock, threshold):\n"
            '    """返回低库存预警文本。"""\n'
            "    pass\n"
        ),
        "tests": [
            {"name": "两个低库存", "call": "low_stock_report({'a': 2, 'b': 5, 'c': 1}, 2)", "expect": "a: 2\nc: 1"},
            {"name": "没有低库存", "call": "low_stock_report({'a': 5}, 2)", "expect": ""},
            {"name": "空库存", "call": "low_stock_report({}, 0)", "expect": "", "hidden": True},
            {"name": "按名称排序含 0", "call": "low_stock_report({'z': 0, 'a': 1}, 1)", "expect": "a: 1\nz: 0", "hidden": True},
        ],
        "hints": [
            "先筛出数量 <= threshold 的条目，再按名称排序。",
            "`sorted((name, qty) for name, qty in stock.items() if qty <= threshold)` 会按元组第一个元素（名称）排序。",
            "把每个 (name, qty) 格式化成 `f'{name}: {qty}'`。",
            "`return '\\n'.join(f'{name}: {qty}' for name, qty in items)`；没有条目时 join 自然得到空串。",
        ],
        "answer_code": (
            "def add_stock(stock, name, qty):\n"
            "    out = dict(stock)\n"
            "    if qty > 0:\n"
            "        out[name] = out.get(name, 0) + qty\n"
            "    return out\n"
            "\n"
            "\n"
            "def total_value(stock, prices):\n"
            "    return sum(qty * prices.get(name, 0) for name, qty in stock.items())\n"
            "\n"
            "\n"
            "def low_stock_report(stock, threshold):\n"
            "    items = sorted((name, qty) for name, qty in stock.items() if qty <= threshold)\n"
            "    return '\\n'.join(f'{name}: {qty}' for name, qty in items)\n"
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
SEED_VERSION = "2"


def seed(store, force: bool = False) -> dict:
    """把内置概念与题目写入 store 并自检。

    首次运行或种子版本变化时会逐题执行自检（每道题要起两个子进程，约 3-5 秒）；
    版本一致时直接跳过，保证重启秒开。
    """
    for c in CONCEPTS:
        store.upsert_concept(c["key"], c["name"], c["summary"], c["stage"], c.get("is_project", 0))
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
