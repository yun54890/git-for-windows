# Git 换行符故障查证助手（RAG + LangGraph）

面向 Git（`git-for-windows`）换行符 / CRLF 类故障的查证助手。项目基于 Pro Git 中文手册与真实 GitHub Issue 构建本地 Chroma 向量库，通过 LangGraph 驱动 Qwen3.5 调用工具检索文档、查找相似 Issue 并阅读详情，输出带 `[S#]` 出处和来源配图的答复，支持多轮补充信息。

## 1. 功能特性

- **知识库**：Pro Git 第二版中文版 102 篇、`git-for-windows/git` 公开 Issue 473 条，统一切片入库
- **检索**：BGE 本地嵌入 + Chroma 持久化索引，支持 kind 过滤、候选扩池、按来源去重
- **Agent**：LangGraph 状态机编排 `search_docs` / `find_cases` / `get_issue` 三个工具
- **答复**：四段式结构（本次现象 / 文档依据 / 历史报告 / 待确认事项），强制 `[S#]` 引用校验
- **交互**：FastAPI 接口 + 本地网页，支持两轮追问、来源卡片、配图灯箱、工具 trace
- **评测**：14 道自编检索题，提供 baseline vs improved 对照与 2×2 消融实验

## 2. 项目与主案例

| 项 | 内容 |
|---|---|
| 项目 | Git（仓库 `git-for-windows`） |
| 知识库 | Pro Git 第二版中文版（102 篇）+ 公开 Issue（473 条），快照日期 `2026-12-12`，详见 `data/manifest.json` |
| 生成模型 | 机房 Qwen3.5（Ollama，OpenAI 兼容接口），`qwen3.5:9b` |
| 嵌入模型 | `models/bge-small-zh-v1.5`（512 维、归一化、CPU） |

**主案例**（定义在 `tests/test_image_sourage.ipynb` 的 `CASE` 中）：

- 第 1 轮（缺条件）：Windows 上 clone 仓库后 `git status` 显示 `.py` 被修改但 `git diff` 为空，助手先追问需要核对的环境信息
- 第 2 轮（补充信息）：补充 `git version 2.51.0.windows.2`、Windows 11、`.gitattributes` 写有 `* text=auto eol=lf`，助手继续查手册 `text` / `eol` / `core.autocrlf` 并查找相似历史 Issue

## 3. 技术架构

```text
data/manuals.jsonl、issues.jsonl          原始语料 575 条（manual 102 / issue 473）
  → loader.load_documents()               读取为 Document
  → splitter.split_documents()            分块 1574 块（manual 674 / issue 900）
  → embeddings.get_embeddings()           bge-small-zh-v1.5，512 维，归一化，CPU
  → store.build_store()                   Chroma PersistentClient，collection=git_corpus，cosine
  → retriever.search()                    候选 45 → 按 record_id 去重取 top5
  → agent.py（LangGraph）                 工具调用 → synthesize
  → llm.py（Qwen3.5）                     temperature=0，reasoning_effort=none
  → FastAPI + frontend                    答复、来源、配图、trace、多轮 history
```

### 3.1 关键参数

| 项目 | 值 |
|---|---|
| 分块大小 / 重叠 | `1000` / `180`（分隔符 `\n\n`、`\n`、`。`、`！`、`？`、`；`、`. `、空格、空串，`add_start_index=True`） |
| 嵌入模型 | `models/bge-small-zh-v1.5`，512 维，归一化，CPU |
| 向量库 | Chroma 持久化，目录 `chroma_db/`，collection `git_corpus`，HNSW + cosine |
| 召回 | 初筛 45 个块 → 按 `record_id` 去重取前 5 个不同来源 |
| 生成 | `qwen3.5:9b`，`temperature=0`，`timeout=300`，`extra_body={"reasoning_effort": "none"}` |

### 3.2 Agent 工具

| 工具 | 读取资料 | 返回 |
|---|---|---|
| `search_docs(query)` | 手册向量检索（`kind="manual"`，top1） | 手册片段（id / title / source / location / distance / excerpt），标注 `[S#]` |
| `find_cases(query)` | Issue 向量检索（`kind="issue"`，5 条候选） | 候选编号 + 标题 + 位置 + 距离，不含正文 |
| `get_issue(issue_number)` | `data/issues.jsonl` 原始记录 | 正文摘录、`reported_version`、`reported_os`、`metadata`、`notes` |

工具以 JSON 字符串返回，经 `ToolMessage` 交回模型；`trace` 记录每次 `tool_call_id`、参数、返回与耗时；答复使用 `[S#]` 引用，区分本次现象 / 文档依据 / 历史报告 / 待确认事项。

## 4. 目录结构

```text
git-RAG-agent/
├── app/
│   ├── __init__.py
│   └── main.py                    # FastAPI：/api/ask、/api/health + 托管 frontend、/images
├── data/
│   ├── manuals.jsonl              # 102 条手册语料
│   ├── issues.jsonl               # 473 条 Issue 语料
│   ├── manifest.json              # 采集 / 筛选 / 去重说明与 sha256
│   ├── manual_images.json         # 章节 → 配图映射（脚本生成）
│   └── sample_ids.json
├── frontend/
│   ├── index.html                 # 对话页 / 图片预览弹层
│   ├── app.js                     # 多轮 history、localStorage、来源 / trace / 灯箱
│   ├── style.css
│   └── images/                    # 188 张手册配图（脚本生成）
├── models/
│   └── bge-small-zh-v1.5/         # 离线嵌入模型
├── output/                        # 运行产物统一目录
│   ├── logs/                      # 日志
│   ├── qa/                        # 问答结果
├── src/
│   ├── config.py                  # 路径、模型、分块与检索参数
│   ├── loader.py                  # 读取 jsonl 语料
│   ├── splitter.py                # 分块（1000 / 180）
│   ├── embeddings.py              # BGE 本地嵌入
│   ├── store.py                   # 建库 / 清空重建 Chroma
│   ├── main.py                    # 命令行入口：python src/main.py build
│   ├── retriever.py               # 检索：候选 45 → 去重取 top5（可关闭去重 / 过滤做基线）
│   ├── evaluate.py                # 检索对照：baseline vs improved 及消融
│   ├── issue_lookup.py            # Issue 取证：find_cases 前五候选 + get_issue 详情
│   ├── llm.py                     # ChatOpenAI 封装（get_llm）
│   ├── agent.py                   # LangGraph Agent（工具 / 两轮 / 引用）
│   └── build_image_index.py       # 生成配图映射与图片副本
├── tests/
│   ├── test_image_sourage.ipynb   # 两轮问答 + 配图验证 
│   ├── test_seven_steps.ipynb     # 文档→Issue→分块→向量化→建库→召回→答复
│   ├── test_run_evidence.ipynb    # 一次查询串起分块/召回/证据/答复
│   ├── test_issue_retrieval.ipynb # find_cases/get_issue 与 baseline vs improved
│   ├── test_vector_index.ipynb    # 索引配置、重新加载并查询
│   ├── test_agent_tools.ipynb     # 三个工具、两轮问答、tool_calls 与引用
├── chroma_db/                     # 本地向量库（随 git 跟踪，可重建）
├── eval_questions.json            # 14 道检索评测题（G01–G14）
├── requirements.txt               # 依赖声明（pip freeze 全量锁定 151 个包）
├── .env.example                   # 环境变量示例
└── README.md
```

## 5. 快速开始

### 5.1 环境要求

- Python 3.10 及以上（如个别依赖在 3.14 下无轮子，建议使用 3.11 / 3.12 新建虚拟环境）
- 机房 Qwen3.5 服务在 `127.0.0.1:8081` 可访问
- 首次建库或检索需加载 BGE 模型，CPU 运行即可

### 5.2 安装依赖

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

> 当前仓库内的 `.venv` 仅安装了 `pip`，直接运行会缺包，复跑前请先执行上述命令。
> `requirements.txt` 已包含 `fastapi`、`uvicorn`、`chromadb`、`sentence-transformers`、`langchain-*`、`langgraph`、`python-dotenv` 等全部运行时依赖。

### 5.3 环境变量

复制 `.env.example` 为 `.env`，按需修改：

| 变量 | 默认值 | 说明 |
|---|---|---|
| `RAG_API_BASE` | `http://127.0.0.1:8081/v1` | Qwen3.5 OpenAI 兼容服务地址 |
| `RAG_MODEL` | `qwen3.5:9b` | 模型标识 |
| `RAG_BGE_MODEL_DIR` | `<repo>/models/bge-small-zh-v1.5` | 离线嵌入模型目录 |
| `RAG_CHROMA_DIR` | `<repo>/chroma_db` | 向量库目录 |

### 5.4 建库

```powershell
.\.venv\Scripts\python.exe -X utf8 src\main.py build
```

读取语料 → 分块 → 嵌入入库，约 105 秒，日志写入 `output/logs/build.log`。重建期间不要启动 uvicorn，重建后需重启服务。

### 5.5 启动服务

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- 对话页：<http://127.0.0.1:8000/>
- Swagger：<http://127.0.0.1:8000/docs>

> 保持单进程运行，不要开启 `--workers` 多进程。


## 6. 接口与前端

### 6.1 FastAPI 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 返回模型名、服务地址、collection、向量库状态与图片数量 |
| POST | `/api/ask` | 入参 `{"question": "...", "history": [{"role": "user"/"assistant", "content": "..."}]}` |
| GET | `/` | 托管 `frontend/index.html` |
| GET | `/images/*` | 托管 `frontend/images/` |

`POST /api/ask` 出参字段：`question`、`answer`、`finish_reason`、`awaiting_info`、`rounds`、`tool_calls_used`、`trace`、`sources`（`manual` 来源附带 `images`）、`citation_check`、`dialogue`。
### 6.2 前端功能

- 两轮对话：自动将服务端返回的 `dialogue` 作为下一轮 `history`
- 来源卡片：展示 `[S#]`、id、标题、位置、原链接，被引用来源高亮
- 配图：来源下显示缩略图（最多前 3 张，可展开全部），点击弹出灯箱（`Esc` / 点遮罩 / `×` 关闭，可新窗口打开原图）
- 工具 trace：折叠展示工具名、round、`tool_call_id`、参数与返回
- 本地历史：`localStorage` 保存最近 20 条对话与 `history`（key `git-rag-chat-v1`），右上角“新对话”清空
- 交互细节：等待计时提示、滚动跟随底部、上翻不强制拉回、“回到底部”按钮