# StuckPoint · 卡点

> 以「跑通」为唯一评分标准的本地编程陪练（Python 为主，支持 JavaScript）。  
> 不让 AI 教你写代码，让 AI 出题考你、跑你的代码判分、记下你卡住的地方，过几天再拿来考你。

纯标准库实现 · 零第三方依赖 · 数据全部留在本机 · 一条命令启动。

```bash
python app.py        # 打开 http://127.0.0.1:8765
```

---

## 它是什么 / 它不是什么

**是**：一个本地运行的练习工具，围绕四个机制运转——

1. **先猜后讲**：每个概念先给一段代码让你预测输出或找 bug，**答错才讲解**（答对了直接下一题，讲解只在答错时才有价值）。
2. **运行结果是唯一裁判**：每道题带公开用例 + 隐藏用例，你的代码在隔离子进程里真实执行，全部用例通过才算过。AI（如果配置了）只负责出题，**不负责给答案打分**，也不允许回写你编辑器里的代码。
3. **卡点档案 + 间隔重复**：每次失败会自动记一张卡：卡在哪个概念、什么错法（语法 / 运行时异常 / 结果不对 / 超时）。失败后 **1 天**回考，连续答对按 **3 → 7 → 21 天**延长，走完四档才算「消除」。
4. **掌握有明确标准**：同一概念 **3 道不同变式题**全部通过，且该概念下所有卡点都已消除，才算「已掌握」。

**不是**：不是视频课、不是题海、不是 AI 代码生成器，也不是生产级安全沙箱。

---

## 快速开始

要求：Python 3.9+（无需 pip install 任何东西）。  
JavaScript 题目需要本机安装 Node.js（可选，没有也不影响其它功能）。

```bash
git clone https://github.com/iamppt/stuckpoint.git stuckpoint && cd stuckpoint
python app.py
```

首次启动会自动建库（`data/stuckpoint.db`）并写入内置题库：**5 个核心概念 + 1 个 JS 概念 + 2 个小项目（各 3 个里程碑）= 8 个概念 / 24 道题**，全部经过自检（参考答案必须真实跑通全部用例、初始模板必须不能通过）。

| 启动参数 | 默认值 | 说明 |
|---|---|---|
| `--host` | `127.0.0.1` | 只监听本机，不对外暴露 |
| `--port` | `8765` | 端口 |
| `--db` | `data/stuckpoint.db` | SQLite 数据文件（也可用环境变量 `STUCKPOINT_DB`） |
| `--no-browser` | 关 | 启动后不自动打开浏览器 |

也可以用 `python -m stuckpoint` 启动。

---

## 界面怎么用

五个页面：

- **练习**（默认页）：左边是概念地图（进度、到期数、卡点数）和小项目列表，点击任意条目可以直接刷那个概念/项目；中间是题目卡。写代码 → `Ctrl+Enter` 或「运行判题」→ 看结果面板（哪条用例挂了、返回了什么、期望什么）。卡住了点「要提示」。
- **提示阶梯**（5 级，逐级解锁，永不直接给答案）：
  1. 重述现象 → 2. 定位问题 → 3. 对应概念 → 4. 思路 → 5. 对照答案  
  使用了几级提示会随尝试一起记录。
- **路线**：选一个学习目标（入门打基础 / 写自动化小脚本 / 数据处理 / JavaScript 入门 / 做一个小项目），得到一条按顺序过关的路线。**关卡状态只看测试结果**：同概念 3 道题全过且卡点清零才会变成「已掌握」，没有手动打勾。
- **卡点档案**：概念 × 错误类型的热力图（红色 = 未消除卡点，绿色 = 已消除）、到期复习队列、最近尝试记录。可以一键导出 **Markdown**（给人看）或 **Anki CSV**（两列 Front/Back，直接导入 Anki）。
- **粘贴报错**：把报错或代码片段粘进来，模型会归类到最相关的概念、提炼最小可复现片段，然后出一道同概念的找 bug 题（同样要过执行自检才入库）。需要配置 LLM。
- **设置**：LLM 配置、生成变式题、**只读模式**开关（开启后第 5 级「对照答案」被服务端拒绝，必须自己跑通）。

---

## 小项目（里程碑）

两个内置小项目，每个拆成 3 个里程碑，后一个里程碑的初始代码里会带上前面已完成的函数，直接在上面继续写：

| 项目 | 里程碑 1 | 里程碑 2 | 里程碑 3（验收） |
|---|---|---|---|
| 命令行成绩单 | `average(scores)` 平均分 | `rank(records)` 按分数排名、同分按姓名 | `report(records)` 输出多行成绩单文本 |
| 迷你库存账本 | `add_stock(...)` 入库且不改原数据 | `total_value(...)` 库存总价 | `low_stock_report(...)` 低库存预警 |

每个里程碑都有公开用例 + 隐藏用例，全部通过才算完成；3 个里程碑全过且卡点清零 = 项目掌握。

---

## 可选：配置 LLM

不配置也完全可以只用内置题库。想无限扩题、用「粘贴报错」时，在「设置」页填入：

- **接口地址**：任意 OpenAI 兼容的 `/chat/completions` 端点（默认 `https://api.openai.com/v1`）
- **模型**：如 `gpt-4o-mini`、`deepseek-chat` 等
- **API Key**：只保存在本地 SQLite，不会回传给前端，也不会上传到任何别的地方

也可以用环境变量：`STUCKPOINT_LLM_BASE_URL` / `STUCKPOINT_LLM_MODEL` / `STUCKPOINT_LLM_API_KEY`。

自检规则（见 `stuckpoint/generator.py` 与 `seed.validate_question`）：

1. LLM 返回一道题（title / prompt / starter_code / tests / hints / answer_code）；
2. **参考答案必须通过全部用例**；
3. **初始模板不能直接通过**；
4. 任一不满足 → 丢弃重生成（最多 3 次）。

---

## 题库格式：自己加题

内置题在 `stuckpoint/seed.py`，一条题目就是一个 dict：

```python
{
    "id": "slicing-2",                 # 全局唯一
    "concept_key": "slicing",          # 所属概念（is_project=1 的概念就是小项目）
    "kind": "implement",               # predict / debug / implement
    "lang": "python",                  # python（默认）或 javascript
    "title": "实现：循环左移",
    "prompt": "实现 `rotate_left(xs, k)`：……",   # 题面（Markdown）
    "starter_code": "def rotate_left(xs, k):\n    pass\n",
    "tests": [
        {"name": "左移 1 位", "call": "rotate_left([1,2,3,4], 1)", "expect": [2,3,4,1]},
        {"name": "空列表", "call": "rotate_left([], 3)", "expect": [], "hidden": True},
    ],
    "hints": ["重述现象", "定位", "概念", "思路"],   # 第 5 级自动使用 answer_code
    "answer_code": "def rotate_left(xs, k):\n    ...\n",
}
```

- `call` 是一个表达式字符串（Python 或 JS），与答案代码在同一命名空间里 `eval` / `vm` 执行，结果与 `expect` 比较（Python 侧做 JSON 归一化，`tuple` 与 `list` 等价；JS 侧做深度相等比较）。
- `"hidden": true` 的用例只对判题器可见，前端只显示「隐藏用例 · 不展示期望值」；公开用例全过、隐藏用例没过时，提示「公开用例全过，但隐藏用例 x/y 通过」，不泄露隐藏用例细节。
- 改完 `seed.py` 后把 `SEED_VERSION` +1，下次启动会重新自检并覆盖内置题。

---

## 判题与错误归类

代码在临时目录的隔离子进程中执行：Python 用 `python -I`（超时 5 秒，内存 512MB、CPU 10 秒上限，POSIX 生效）；JavaScript 用本机 `node` + `vm` 上下文（超时 5 秒，stdout 也会被捕获）。

| `error_kind` | 含义 | 是否记卡点 |
|---|---|---|
| `empty` | 没改模板 | 否 |
| `syntax` | 语法错误（带行号） | 是 |
| `runtime` | 运行/用例抛异常（带异常类型与行号） | 是 |
| `wrong_value` | 用例返回值不等于期望值 | 是 |
| `timeout` | 超时 | 是 |

> ⚠️ 安全声明：子进程 + 超时 + 资源限制只够**本地学习**用，不是生产级安全沙箱。请只运行你自己写的代码，不要把它暴露到公网。

---

## 卡点调度规则

```
答错（任意非 empty 错误） → 卡点卡片 reps+1，间隔回到第 0 档 = 1 天后回考
答对（同概念出题/复习通过）→ 该概念下所有未消除卡点前进一步：
        1 天 → 3 天 → 7 天 → 21 天 → 消除（resolved=1）
```

选题顺序（`GET /api/next`）：

1. 指定了 `?concept=key` → 只出该概念/项目的题（优先没做过的）；
2. 有到期卡点 → 优先出该概念的题（优先未做过的变式题）；
3. 否则按阶段推未掌握概念的新题；
4. 全部掌握 → 挑最久没做过的一道复习。

---

## 数据与 API

所有数据只在本地 SQLite（`data/stuckpoint.db`）里，包含 `concepts / questions / attempts / cards / settings` 五张表（旧版数据库启动时会自动补列迁移）。

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/overview` | 概念列表 + 掌握状态 + 到期数 + 总尝试数 |
| GET | `/api/next` | 下一道该做的题（可选 `?concept=key`；`reason`: `review` / `new` / `practice`） |
| GET | `/api/question?id=…` | 题目公开视图（隐藏用例不暴露期望值） |
| POST | `/api/attempt` | 判题并更新卡点，body：`{question_id, code, hint_level}` |
| GET | `/api/hint?question_id=…&level=…` | 提示阶梯第 n 级（最后一级是答案；只读模式开启时返回 403） |
| GET | `/api/roadmap?goal=…` | 学习目标 → 路线图（关卡状态由测试结果推导） |
| GET | `/api/cards` | 热力图 + 卡点卡片 + 最近尝试 |
| GET | `/api/export?format=md\|csv` | 导出卡点档案：Markdown 或 Anki CSV |
| GET/POST | `/api/settings` | 读取 / 保存 LLM 配置与 `strict_mode`（API Key 不回显） |
| POST | `/api/generate` | 用 LLM 生成变式题并通过执行自检后入库 |
| POST | `/api/repro` | 粘贴报错 → 归类概念 + 最小复现 → 生成同概念题（需要 LLM） |

---

## 测试

```bash
python -m unittest discover -s tests -v
```

覆盖：Python/JavaScript 沙箱执行、隐藏用例遮蔽、间隔重复档位、卡点晋升与掌握判定、选题顺序与按概念选题、路线图随测试推进、Markdown/CSV 导出、旧库迁移、只读模式拒绝答案级提示、LLM 返回解析与自检拒绝、HTTP API 冒烟。

---

## 目录结构

```
stuckpoint/
├── app.py                  # 启动入口
├── stuckpoint/
│   ├── api.py              # HTTP 路由 + 静态文件 + 判题流程编排
│   ├── store.py            # SQLite 存储层（含旧库迁移）
│   ├── runner.py           # 子进程执行学习者代码（Python / JavaScript）
│   ├── grader.py           # 判题器：四类错误归类、隐藏用例遮蔽
│   ├── scheduler.py        # 间隔重复 1/3/7/21 天
│   ├── seed.py             # 内置概念/项目与 24 道种子题（含自检）
│   ├── roadmap.py          # 学习目标 → 路线图
│   ├── export.py           # 卡点导出 Markdown / Anki CSV
│   ├── generator.py        # LLM 出题、粘贴报错归类 + 执行自检入库
│   ├── llm.py              # OpenAI 兼容接口（可选）
│   └── cli.py              # 命令行参数
├── web/                    # 前端单页（原生 HTML/CSS/JS，无构建、离线可用）
└── tests/test_core.py
```

---

## Roadmap

- [x] 粘贴报错 → 抽最小复现 → 生成同概念变式题
- [x] 学习目标 → 概念路线图（关卡由测试把关，不靠打勾）
- [x] 项目驱动里程碑 + 验收用例
- [x] 导出卡点为 Markdown / Anki
- [x] 多语言执行器（JavaScript；Go 在计划中）
- [x] 只读模式：服务端禁用答案回显，确保代码只能自己写

## 参与贡献

欢迎提 Issue / PR：新的内置概念与题目（记得先跑 `tests` 和种子自检）、前端体验改进、更多题型、新的判题校验都很有价值。  
加题只需改 `stuckpoint/seed.py` 并在 PR 里贴出 `python3 -m unittest` 的结果。

## License

MIT
