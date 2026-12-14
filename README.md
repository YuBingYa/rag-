# 📚 课程知识库问答系统（LangChain RAG）

一个基于 **LangChain** 的课程知识库 RAG 问答系统。管理员上传课程讲义、实验指导、培养方案、通知文件等文档后，学生即可在浏览器中向知识库提问，系统检索相关片段并由大语言模型生成**带来源引用的回答**，有效缓解大模型「幻觉」问题。

> 毕业设计 / 课程设计项目。无 Docker、无 Redis，Windows 本机与 Linux 服务器**同一套代码**直接运行。

---

## ✨ 功能特性

- 🔐 **注册 / 登录 / 修改密码**：JWT 双令牌鉴权 + bcrypt 密码加盐哈希
- 👑 **角色权限（RBAC）**：知识库管理页仅管理员可访问；普通用户可上传自己的资料 + 问答
- 📁 **知识库管理**：上传 PDF / Word / Markdown / 文本，自动解析、分块、向量化入库，支持分块预览与删除
- 🔍 **扫描版 PDF 的 OCR 识别**：无文字层的扫描件自动回退 RapidOCR 中文识别，图片也能入库
- 💬 **RAG 问答**：混合检索（稠密向量 + BM25 关键词 → RRF 融合），回答带 `[1][2]` 引用编号并展示来源片段
- 📌 **可溯源引用**：每条回答下方展示引用的知识库片段（来源文档 + 页码），点击编号可定位
- 🎓 **期末复习模式**：普通问答 / 考点总结 / 背诵简答 / 生成考题，一套提示词切换
- 🏷️ **课程标签过滤**：文档按课程归类，问答时可限定只检索某门课的片段
- 🧠 **多模型可切换**：DeepSeek / 通义千问 Qwen / 智谱 GLM 一套代码切换，前端下拉实时选择
- 💾 **多用户多会话**：会话按用户隔离、按最近消息时间排序，历史持久化，重新登录可恢复
- ⚡ **企业级性能**：SSE 流式输出、检索缓存、每用户限流、结构化日志、启动预热、异步并行检索
- 🧪 **自动评测与单元测试**：内置 RAGAS 评测脚本 + pytest 单元测试（16 个用例）

## 🖼️ 界面预览

### 怎么加图片

1. 在项目根目录建一个图片文件夹：`docs/images/`（没有就 `mkdir docs/images`）。
2. 把截图放进去，起个清晰的名字，比如 `chat.png`、`admin.png`、`login.png`。
3. 在 README 里用**相对路径**引用：

   ```markdown
   ![问答对话页](docs/images/chat.png)
   ```

4. 把图片和 README 一起提交推送（`git add docs/images README.md && git commit && git push`），GitHub / Gitee 会自动渲染出来。

> 提示：截图建议 PNG 格式、宽度控制在 1000px 以内（太大网页加载慢）；需要控制显示尺寸时用 HTML 写法：`<img src="docs/images/chat.png" width="600">`。

### 截图位置示例

```markdown
![登录页](docs/images/login.png)

![问答对话页](docs/images/chat.png)

![知识库管理页](docs/images/admin.png)
```

建议截图：登录页、问答页（会话侧栏 + 复习模式/课程下拉 + 流式回答 + 引用卡片）、知识库管理页（文档列表 + 分块预览）。

## 🏗️ 系统架构

```
┌──────────────────────────────────────────────────────┐
│  表示层     Vue 3 + Element Plus（登录/注册/会话/对话/知识库管理）│
└────────────────────────┬─────────────────────────────┘
                         │ REST + SSE (/api/*)
┌────────────────────────▼─────────────────────────────┐
│  应用层     FastAPI 路由（auth/documents/conversations/chat）│
│            依赖注入（认证、RBAC、限流）、请求日志中间件          │
└────────────────────────┬─────────────────────────────┘
                         │
┌────────────────────────▼─────────────────────────────┐
│  检索生成   RAG 链路：混合检索(Chroma稠密+BM25) → RRF融合        │
│             → 可选重排 → 提示词组装 → LLM 流式生成             │
│            性能组件：TTL缓存 / 滑动窗口限流 / 启动预热            │
└───────┬───────────────────────────────┬─────────────┘
        │                               │
┌───────▼──────────┐           ┌────────▼─────────────┐
│ PostgreSQL       │           │ Chroma（向量库）      │
│ 用户/会话/消息/文档 │           │ + 本地文件(uploads)   │
└──────────────────┘           └──────────────────────┘
```

## 🧰 技术栈

| 层 | 技术 |
|---|---|
| Web 框架 | FastAPI（异步）+ SQLAlchemy 2.x（async）+ Pydantic v2 |
| RAG 框架 | **LangChain 1.x**（langchain-core / langchain-community） |
| 向量库 | Chroma（`langchain-chroma`），本地持久化 |
| 关键词检索 | BM25（`rank-bm25`）+ jieba 中文分词 |
| 向量模型 | bge-small-zh-v1.5（默认，95MB）；可选 bge-m3 |
| 大语言模型 | DeepSeek / Qwen / GLM（可切换，`llm_provider` 工厂封装） |
| 业务数据库 | PostgreSQL（生产）/ SQLite（本地开发，`DATABASE_URL` 覆盖） |
| 前端 | Vue 3 + Vite + Element Plus + Pinia |
| 认证 | JWT（python-jose）+ bcrypt（passlib） |
| 评测 | RAGAS |

## 📋 核心流程：一次问答发生了什么

1. **鉴权 + 限流**：JWT 校验身份，滑动窗口判断是否超频（默认 30 次/分）。
2. **会话与历史**：读取（或新建）会话，取最近 N 条历史消息作为多轮上下文。
3. **混合检索**（并行执行）：
   - 稠密向量：问题经 bge-small 向量化后在 Chroma 中做相似度检索；
   - 关键词：jieba 分词后经 BM25 计算相关性。
4. **RRF 融合**：`score = Σ 1/(k + rank)` 合并两路排名，取前 6 个片段。
5. **（可选）重排**：bge-reranker 交叉编码器精排（默认关闭）。
6. **提示词组装**：系统提示 + 带 `[n]` 编号的参考资料 + 历史对话 + 用户问题。
7. **流式生成**：LLM 逐 token 输出，经 SSE 推送前端。
8. **引用回填与落库**：解析回答中的引用编号，只保留被真正引用的片段，与回答一起持久化。

## 🚀 快速开始

### 环境要求

| 依赖 | 版本 | Windows | Linux |
|---|---|---|---|
| Python | **3.11**（3.13 缺 chromadb 原生组件 wheel） | python.org | `apt install python3.11` |
| Node.js | 18+ | nodejs.org | `apt install nodejs npm` |
| PostgreSQL | 16 | EDB 安装器 | `apt install postgresql` |

> 本地快速体验**无需装 PostgreSQL**：默认用 SQLite。

### 1. 克隆与后端

```bash
git clone <your-repo-url>
cd <repo>

# 后端
cd backend
cp .env.example .env          # 编辑 .env：填至少一个 LLM 的 API Key
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-rag.txt
uvicorn app.main:app --port 8000   # 加 --reload 可热更新
```

> 国内网络建议加清华镜像：`pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple`

### 2. 前端（两种方式任选）

```bash
# 方式 A：开发模式（热更新，前端跑在 http://localhost:5173）
cd ../frontend && npm install && npm run dev

# 方式 B：生产模式（后端单进程托管，访问 http://localhost:8000）
cd ../frontend && npm install && npm run build
# build 后重启后端，直接访问 http://localhost:8000（后端已托管 dist）
```

### 3. 首次启动

- 管理员账号：**`admin / 123456`**（首次启动自动创建，生产环境请改密）
- 首次上传文档会自动下载 `bge-small-zh-v1.5`（约 95MB，仅一次，默认走 hf-mirror 镜像）
- 接口文档（Swagger）：http://localhost:8000/docs

## ⚙️ 配置说明（.env）

```ini
# ── 数据库 ──
# 留空 = 用 PostgreSQL（生产）；填 sqlite 串 = 用 SQLite（本地免装库）
DATABASE_URL=sqlite+aiosqlite:///./rag.db
# DATABASE_URL=                    # 生产：留空并填下面 POSTGRES_*
POSTGRES_HOST=localhost
POSTGRES_USER=rag
POSTGRES_PASSWORD=rag_password
POSTGRES_DB=rag_kb

# ── 安全 ──
SECRET_KEY=改成一段足够长的随机字符串

# ── 默认 LLM 提供方：deepseek | qwen | glm ──
DEFAULT_LLM_PROVIDER=deepseek

# DeepSeek（Anthropic 兼容接口）
DEEPSEEK_API_KEY=sk-xxx
DEEPSEEK_BASE_URL=https://api.deepseek.com/anthropic
DEEPSEEK_MODEL=deepseek-v4-pro

# 通义千问 Qwen（OpenAI 兼容，需文本模型如 qwen-plus）
QWEN_API_KEY=
QWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_MODEL=qwen-plus

# 智谱 GLM（OpenAI 兼容）
GLM_API_KEY=
GLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
GLM_MODEL=glm-4-flash

# ── Embedding / Rerank ──
EMBEDDING_MODEL=BAAI/bge-small-zh-v1.5
RERANK_MODEL=BAAI/bge-reranker-v2-m3
RERANK_ENABLED=false          # bge-reranker 需另下约 2.2GB，默认关闭

# ── 性能（M4）──
RETRIEVAL_CACHE_TTL=600       # 检索缓存 TTL（秒）
RATE_LIMIT_PER_MINUTE=30      # 每用户每分钟问答上限
```

### 切换大模型

1. 后端：`.env` 里设置 `DEFAULT_LLM_PROVIDER`，并填对应 `*_API_KEY`。
2. 前端：聊天输入框左侧下拉实时切换（未配置 Key 的选项自动禁用）。

## 📖 使用指南

### 普通用户：问答

1. 注册账号并登录（或用管理员账号）。
2. 进入「问答」页，左侧会话列表可新建 / 重命名 / 删除会话，会话按最近消息时间排序。
3. 顶部可**选择课程**（点「＋ 添加课程」手动新增）和**复习模式**（普通问答 / 考点总结 / 背诵简答 / 生成考题）。
4. 输入问题（如「这门课的实验三怎么做？」），Enter 发送。
5. 回答以流式逐字显示，引用编号 `[1][2]` 可点击定位到下方「参考来源」卡片，回答可一键复制。

### 上传自己的复习资料

1. 点击「上传资料」，选文件 + 课程 + 文档类型，上传后自动解析入库（扫描版 PDF 会走 OCR）。
2. 左侧「我的资料」区按类型分组显示你上传的文件，可单独删除（文档 + 向量 + 源文件一并清除）。

### 管理员：知识库管理

1. 用 `admin` 登录，点击右上角「知识库管理」。
2. 上传 PDF / Word / Markdown / 文本，等待状态变为「就绪」。
3. 「分块预览」查看切分结果；「删除」可移除文档及其全部向量。

## 🔌 API 一览

| 方法 | 路径 | 说明 | 权限 |
|---|---|---|---|
| POST | `/api/auth/register` | 注册 | 公开 |
| POST | `/api/auth/login` | 登录，返回双令牌 | 公开 |
| GET | `/api/auth/me` | 当前用户信息 | 登录 |
| POST | `/api/auth/change-password` | 修改密码 | 登录 |
| GET | `/api/llm/providers` | 可选模型列表 | 登录 |
| POST | `/api/documents` | 上传文档（支持 course_name / doc_type） | 登录 |
| GET | `/api/documents` | 全部文档列表 | 管理员 |
| GET | `/api/documents/mine` | 我上传的文档 | 登录 |
| GET | `/api/documents/{id}/chunks` | 分块预览 | 管理员 |
| DELETE | `/api/documents/{id}` | 删除文档（文档+分块+向量+源文件） | 管理员 / 本人 |
| GET | `/api/courses` | 课程列表 | 登录 |
| GET | `/api/conversations` | 会话列表 | 登录 |
| POST | `/api/conversations` | 新建会话 | 登录 |
| PATCH | `/api/conversations/{id}` | 重命名会话 | 登录 |
| DELETE | `/api/conversations/{id}` | 删除会话 | 登录 |
| GET | `/api/conversations/{id}/messages` | 历史消息 | 登录 |
| POST | `/api/chat` | 流式问答（SSE） | 登录 |
| GET | `/api/stats` | 缓存命中率 / 限流状态 | 管理员 |
| GET | `/api/health` | 健康检查 | 公开 |

SSE 事件协议（`POST /api/chat`，`Content-Type: text/event-stream`）：

```json
{"type":"token","content":"栈"}
{"type":"citations","citations":[{"index":1,"chunk_id":1,"document_title":"数据结构讲义","page":3,"content":"..."}]}
{"type":"done","conversation_id":1,"message_id":2}
{"type":"error","message":"..."}
```

请求体（`POST /api/chat`）：

```json
{"question": "栈遵循什么原则？", "conversation_id": 1, "provider": "deepseek", "course_filter": "数据结构", "review_mode": "summary"}
```

- `course_filter`：课程名，留空不限；`review_mode`：`default` / `summary` / `recite` / `quiz`。

## 🧪 RAGAS 评测

```bash
cd backend
pip install ragas==0.4.4
python eval/ragas_eval.py --provider deepseek --judge glm
# 产出 eval/ragas_report.json（明细）+ eval/ragas_report.md（均值）
```

评测指标：忠实度（Faithfulness）、答案相关性（Answer Relevancy）、上下文精确率/召回率（Context Precision/Recall）。样例评测集见 `backend/eval/qa_dataset.json`，可替换为自己的数据。

## ☁️ Linux 服务器部署

完整的 systemd + Nginx + PostgreSQL 部署步骤见 **[docs/deploy-linux.md](docs/deploy-linux.md)**，含 SSE 缓冲关闭、开机自启、HTTPS、备份等。

## 📁 项目结构

```
backend/
  app/
    core/      配置、安全、llm_provider 模型工厂、cache/ratelimit/logging、review_prompts
    api/       auth / providers / documents / conversations / chat / stats / courses
    db/        engine / session / 建表与种子
    models/    user / document / chunk / conversation / message
    schemas/   Pydantic 校验
    rag/       loaders / splitter / embeddings / vectorstore / bm25 / rerank / ocr
    services/  document_service（摄入）/ chat_service（混合检索+流式）
  tests/       pytest 单元测试
  eval/        RAGAS 评测脚本 + 样例评测集
  requirements.txt / requirements-rag.txt / .env.example
frontend/
  src/
    views/     Login / Register / Chat / Profile / KnowledgeAdmin
    stores/    auth / llm / chat (Pinia)
    api/       axios 封装 + SSE 客户端
.claude/        agents / skills（提交代理、质量检查、单元测试等）
.githooks/      pre-commit 提交拦截钩子
docs/
  deploy-linux.md       Linux 部署文档
  thesis-material.md    论文技术材料
```

## 💡 设计亮点

1. **混合检索 + RRF 融合**：语义检索与关键词检索互补，只用排名融合（免调权），稳定优于单一向量检索。
2. **可溯源引用**：回答的每个结论都能回溯到知识库原文片段，契合教育场景对准确性的要求。
3. **多模型可切换**：`llm_provider` 工厂统一封装 DeepSeek（Anthropic 兼容）/ Qwen / GLM（OpenAI 兼容），前端下拉实时切换。
4. **无外部依赖部署**：不依赖 Docker / Redis，缓存与限流均为进程内实现，Windows / Linux 同一套代码。
5. **性能优化**：异步 + 线程池、检索并行化、TTL 缓存、启动预热（首问延迟 33s → 25ms）、结构化日志可观测。

## ❓ 常见问题

| 现象 | 处理 |
|---|---|
| `ModuleNotFoundError` | 确认激活 venv 后装了两个 requirements |
| 首次提问很慢 | 首次加载 embedding 模型所致，系统已后台预热，等日志出现 `warmup done` 再问 |
| 回答卡住不流式 | 生产环境检查 Nginx 是否配了 `proxy_buffering off` |
| 上传大文件报 413 | 调大 Nginx `client_max_body_size` |
| 切换 Qwen 提问报错 | Qwen 需用文本模型（如 `qwen-plus`），图像模型不可用于问答 |
| 扫描版 PDF 识别失败 | 扫描件走 OCR，需先装 `requirements-rag.txt`（含 rapidocr + pymupdf）；大文件（几百页）OCR 较慢，属正常 |
| 首次上传很慢 | 首次会加载 embedding 模型，且扫描件首次会加载 OCR 模型，属正常 |

## 📄 许可证与声明

本项目仅用于学习与教学用途。请在 `.env` 中填写你自己的 API Key，**切勿将含真实 Key 的 `.env` 提交到公开仓库**。
