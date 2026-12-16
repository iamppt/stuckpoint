# StuckPoint · 卡点

> 以「跑通」为唯一评分标准的本地 Python 编程陪练。  
> 不让 AI 教你写代码，让 AI 出题考你、跑你的代码判分、记下你卡住的地方，过几天再拿来考你。

纯标准库实现 · 零第三方依赖 · 数据全部留在本机 · 一条命令启动。

```bash
python app.py        # 打开 http://127.0.0.1:8765
```

---

## 它是什么 / 它不是什么

**是**：一个本地运行的 Python 练习工具，围绕四个机制运转——

1. **先猜后讲**：每个概念先给一段代码让你预测输出或找 bug，**答错才讲解**（答对了直接下一题，讲解只在答错时才有价值）。
2. **运行结果是唯一裁判**：每道题带公开用例 + 隐藏用例，你的代码在隔离子进程里真实执行，全部用例通过才算过。AI（如果配置了）只负责出题，**不负责给答案打分**，也不允许回写你编辑器里的代码。
3. **卡点档案 + 间隔重复**：每次失败会自动记一张卡：卡在哪个概念、什么错法（语法 / 运行时异常 / 结果不对 / 超时）。失败后 **1 天**回考，连续答对按 **3 → 7 → 21 天**延长，走完四档才算「消除」。
4. **掌握有明确标准**：同一概念 **3 道不同变式题**全部通过，且该概念下所有卡点都已消除，才算「已掌握」。

**不是**：不是视频课、不是题海、不是 AI 代码生成器，也不是生产级安全沙箱。

---

## 快速开始

要求：Python 3.9+（无需 pip install 任何东西）。

```bash
git clone https://github.com/iamppt/stuckpoint.git stuckpoint && cd stuckpoint
python app.py
```

首次启动会自动建库（`data/stuckpoint.db`）并写入内置题库：**5 个概念 × 3 道变式题 = 15 题**，全部经过自检（参考答案必须真实跑通全部用例、初始模板必须不能通过）。

| 启动参数 | 默认值 | 说明 |
|---|---|---|
| `--host` | `127.0.0.1` | 只监听本机，不对外暴露 |
| `--port` | `8765` | 端口 |
| `--db` | `data/stuckpoint.db` | SQLite 数据文件（也可用环境变量 `STUCKPOINT_DB`） |
| `--no-browser` | 关 | 启动后不自动打开浏览器 |

也可以用 `python -m stuckpoint` 启动。

---

## 界面怎么用

- **练习**（默认页）：左边是概念地图（进度、到期数、卡点数），中间是题目卡。写代码 → `Ctrl+Enter` 或「运行判题」→ 看结果面板（哪条用例挂了、返回了什么、期望什么）。卡住了点「要提示」。
- **提示阶梯**（5 级，逐级解锁，永不直接给答案）：
  1. 重述现象 → 2. 定位问题 → 3. 对应概念 → 4. 思路 → 5. 对照答案  
  使用了几级提示会随尝试一起记录。
- **卡点档案**：概念 × 错误类型的热力图（红色 = 未消除卡点，绿色 = 已消除）、到期复习队列、最近尝试记录。
- **设置**：可选配置 LLM（OpenAI 兼容接口），按概念生成新的变式题。生成的题会先跑参考答案做**执行自检**，通过才入库；不通过自动重试，最多 3 次。

---

## 可选：配置 LLM 生成变式题

不配置也完全可以只用内置题库。想无限扩题时，在「设置」页填入：

- **接口地址**：任意 OpenAI 兼容的 `/chat/completions` 端点（默认 `https://api.openai.com/v1`）
- **模型**：如 `gpt-4o-mini`、`deepseek-chat` 等
- **API Key**：只保存在本地 SQLite，不会回传给前端，也不会上传到任何别的地方

也可以用环境变量：`STUCKPOINT_LLM_BASE_URL` / `STUCKPOINT_LLM_MODEL` / `STUCKPOINT_LLM_API_KEY`。

自检规则（见 `stuckpoint/generator.py` 与 `seed.validate_question`）：

1. LLM 返回一道题（title / prompt / starter_code / tests / hints / answer_code）；
2. **参考答案必须通过全部用例**；
3. **初始模板不能直接通过**；
4. 任一不满足 → 丢弃重生成。

---

## 题库格式：自己加题

内置题在 `stuckpoint/seed.py`，一条题目就是一个 dict：

```python
{
    "id": "slicing-2",                 # 全局唯一
    "concept_key": "slicing",          # 所属概念
    "kind": "implement",               # predict / debug / implement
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

- `call` 是一个 **Python 表达式字符串**，在答案代码同一命名空间里用 `eval` 执行，结果与 `expect` 比较（比较前做 JSON 归一化，`tuple` 与 `list` 等价）。
- `"hidden": true` 的用例只对判题器可见，前端只显示「隐藏用例 · 不展示期望值」；公开用例全过、隐藏用例没过时，提示「公开用例全过，但隐藏用例 x/y 通过」，不泄露隐藏用例细节。
- 改完 `seed.py` 后把 `SEED_VERSION` +1，下次启动会重新自检并覆盖内置题。

---

## 判题与错误归类

代码在临时目录的隔离子进程中执行（`python -I`），超时 5 秒，内存 512MB、CPU 10 秒上限（`resource` 限制，POSIX 生效）。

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

1. 有到期卡点 → 优先出该概念的题（优先未做过的变式题）；
2. 否则按阶段推未掌握概念的新题；
3. 全部掌握 → 挑最久没做过的一道复习。

---

## 数据与 API

所有数据只在本地 SQLite（`data/stuckpoint.db`）里，包含 `concepts / questions / attempts / cards / settings` 五张表。

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/overview` | 概念列表 + 掌握状态 + 到期数 + 总尝试数 |
| GET | `/api/next` | 下一道该做的题（`reason`: `review` / `new` / `practice`） |
| GET | `/api/question?id=…` | 题目公开视图（隐藏用例不暴露期望值） |
| POST | `/api/attempt` | 判题并更新卡点，body：`{question_id, code, hint_level}` |
| GET | `/api/hint?question_id=…&level=…` | 提示阶梯第 n 级（最后一级是答案） |
| GET | `/api/cards` | 热力图 + 卡点卡片 + 最近尝试 |
| GET/POST | `/api/settings` | 读取 / 保存 LLM 配置（API Key 不回显） |
| POST | `/api/generate` | 用 LLM 生成变式题并通过执行自检后入库 |

---

## 测试

```bash
python -m unittest discover -s tests -v
```

覆盖：沙箱执行（通过 / 结果不对 / 语法错 / 运行时错 / 超时 / stdout 捕获）、隐藏用例遮蔽、间隔重复档位、卡点晋升与掌握判定、选题顺序、LLM 返回解析与自检拒绝、HTTP API 冒烟。

---

## 目录结构

```
stuckpoint/
├── app.py                  # 启动入口
├── stuckpoint/
│   ├── api.py              # HTTP 路由 + 静态文件 + 判题流程编排
│   ├── store.py            # SQLite 存储层
│   ├── runner.py           # 子进程执行学习者代码
│   ├── grader.py           # 判题器：四类错误归类、隐藏用例遮蔽
│   ├── scheduler.py        # 间隔重复 1/3/7/21 天
│   ├── seed.py             # 内置概念与 15 道种子题（含自检）
│   ├── generator.py        # LLM 出题 + 执行自检入库
│   ├── llm.py              # OpenAI 兼容接口（可选）
│   └── cli.py              # 命令行参数
├── web/                    # 前端单页（原生 HTML/CSS/JS，无构建、离线可用）
└── tests/test_core.py
```

---

## Roadmap

- [ ] 粘贴报错 → 抽最小复现 → 生成同概念变式题
- [ ] 学习目标 → 概念路线图（关卡由测试把关，不靠打勾）
- [ ] 项目驱动里程碑 + 验收用例
- [ ] 导出卡点为 Markdown / Anki
- [ ] 多语言执行器（JS / Go）
- [ ] 锁死「只读模式」：服务端禁用答案回显，确保代码只能自己写

## 参与贡献

欢迎提 Issue / PR：新的内置概念与题目（记得先跑 `tests` 和种子自检）、前端体验改进、更多题型、新的判题校验都很有价值。  
加题只需改 `stuckpoint/seed.py` 并在 PR 里贴出 `python3 -m unittest` 的结果。

## License

MIT
