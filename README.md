# 课程知识库问答系统（LangChain RAG）

基于 **LangChain** 的检索增强生成（RAG）问答系统，面向高校课程复习场景。系统将课程讲义、实验指导、培养方案、通知文件等文档向量化入库，学生提问时先做混合检索召回相关片段，再由大语言模型生成**带来源引用**的回答，有效抑制大模型幻觉，保证答案可追溯、可验证。

> 全栈项目：FastAPI + LangChain + Chroma + Vue 3。无 Docker、无 Redis，Windows 本机与 Linux 服务器同一套代码直接运行。

---

## ✨ 核心特性

- **混合检索**：Chroma 稠密向量 + BM25 关键词（jieba 分词）双路召回，经 **RRF（Reciprocal Rank Fusion）** 融合排序，语义与关键词互补
- **引用溯源**：回答中的 `[n]` 编号与知识库片段一一对应，前端展示来源文档与页码，点击可定位
- **扫描件 OCR**：无文字层的扫描版 PDF 自动回退 **RapidOCR**（中文识别）+ PyMuPDF 渲染，图片也能入库
- **期末复习模式**：普通问答 / 考点总结 / 背诵简答 / 生成考题四套提示词，前端一键切换
- **课程标签过滤**：文档按课程归类，检索时可按课程维度限定范围
- **多模型可切换**：`llm_provider` 工厂统一封装 DeepSeek（Anthropic 兼容）/ Qwen / GLM（OpenAI 兼容），前端下拉实时切换
- **多用户多会话**：会话按用户隔离、按最近消息时间排序，历史持久化，重新登录可恢复
- **权限控制**：JWT + bcrypt，基于角色的访问控制（管理员管理知识库，普通用户可上传资料 + 问答）
- **工程化**：SSE 流式输出、检索结果缓存、每用户限流、异步并行检索、启动预热、结构化日志、数据库连接池

## 🖼️ 界面截图

![问答对话页](docs/images/chat.png)

## 🏗️ 系统架构

```
┌──────────────────────────────────────────────────────┐
│  表示层     Vue 3 + Element Plus（登录/会话/对话/知识库管理）│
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

| 层 | 技术选型 |
|---|---|
| Web 框架 | FastAPI（异步）+ SQLAlchemy 2.x（async）+ Pydantic v2 |
| RAG 框架 | LangChain 1.x（langchain-core / langchain-community / langchain-chroma） |
| 向量库 | Chroma（本地持久化，Windows/Linux 通用） |
| 关键词检索 | BM25（rank-bm25）+ jieba 中文分词 |
| 向量模型 | bge-small-zh-v1.5（95MB，本地 CPU 推理） |
| 重排模型 | bge-reranker-v2-m3（可选，默认关闭） |
| OCR | RapidOCR（onnxruntime）+ PyMuPDF |
| 大语言模型 | DeepSeek / Qwen / GLM（可切换） |
| 业务数据库 | PostgreSQL（生产）/ SQLite（本地开发） |
| 前端 | Vue 3 + Vite + Element Plus + Pinia |
| 认证 | JWT（python-jose）+ bcrypt（passlib） |
| 测试/评测 | pytest + RAGAS |

## 🔍 核心实现

### 1. 混合检索与 RRF 融合

单一稠密向量对专业术语、精确关键词（课程编号、函数名）召回不足，因此引入 BM25 关键词检索互补。两路结果并行执行（`asyncio.gather`），用 **RRF** 融合：

```
score(d) = Σ 1 / (k + rank_i(d))
```

RRF 只利用排名而非原始分数，避免了两路打分尺度不一致的问题，无需调权即可稳定融合，最终取前 N 个片段。

### 2. 引用溯源机制

每个检索片段分配编号 `[1]...[n]`，提示词要求模型在引用处标注编号。生成完成后按回答中实际出现的编号反查片段，前端以「来源卡片」展示片段内容、来源文档与页码。这一机制使回答的每个结论都能回溯到知识库原文。

### 3. 扫描件 OCR

文档解析采用「文字层优先、OCR 兜底」策略：PDF 先用 PyPDFLoader 提取文字层，若全部为空（扫描件）则自动回退 RapidOCR——PyMuPDF 将每页渲染为图片，RapidOCR 做中文识别，逐页还原文字。

### 4. 多模型可切换

`llm_provider` 工厂根据 `.env` 配置动态构建模型实例，统一封装两类接口：DeepSeek 走 Anthropic 兼容协议（`ChatAnthropic`，已关闭思考块以加速），Qwen / GLM 走 OpenAI 兼容协议（`ChatOpenAI`）。前端聊天框下拉实时切换，未配置 Key 的选项自动禁用。

### 5. 会话与流式问答

问答接口采用 **SSE（text/event-stream）** 逐 token 推送，事件协议为结构化 JSON（`token` / `citations` / `done` / `error`），显著降低首字延迟。会话、消息、引用均落库，支持多轮上下文与历史恢复。

## ⚡ 性能优化

| 手段 | 实现 | 效果 |
|---|---|---|
| 异步 + 线程池 | 解析、向量化、OCR 等 CPU 密集操作放入 `asyncio.to_thread` | 不阻塞事件循环 |
| 检索并行化 | 向量与 BM25 用 `asyncio.gather` 并发 | 降低首字延迟 |
| 检索缓存 | 进程内 TTL + LRU 缓存（无 Redis 方案） | 重复问题直接命中 |
| 启动预热 | 后台预载 embedding / 向量库 / BM25 / OCR | 首问延迟 33s → 25ms |
| 限流 | 每用户滑动窗口（默认 30 次/分） | 防滥用、保稳定 |
| 连接池 | PostgreSQL 连接池（SQLite 单连接） | 生产高并发 |
| 结构化日志 | 请求耗时 / 检索延迟 / 缓存命中 key=value 格式 | 可观测、可接日志平台 |

## 📊 测试与评测

**单元测试**（pytest，16 个用例全部通过）：覆盖复习提示词分发、中文分词、RRF 融合、密码哈希、文本分块等纯逻辑。

**RAGAS 自动评测**（DeepSeek 生成 / GLM 评判，5 个样本）：

| 指标 | 得分 |
|---|---|
| Faithfulness（忠实度） | 1.0 |
| Context Precision（上下文精确率） | 1.0 |
| Context Recall（上下文召回率） | 1.0 |
| Answer Relevancy（答案相关性） | 0.55 |

## 🚀 快速开始

### 环境要求

| 依赖 | 说明 |
|---|---|
| Python | **3.11**（3.13 缺 chromadb 原生组件 wheel） |
| Node.js | 18+ |
| PostgreSQL | 16（本地体验可跳过，默认用 SQLite） |

### 后端

```bash
cd backend
cp .env.example .env          # 填写至少一个 LLM 的 API Key
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-rag.txt
uvicorn app.main:app --port 8000
```

### 前端

```bash
cd frontend
npm install
npm run build                 # 生产模式：后端单进程托管，访问 http://localhost:8000
# 或 npm run dev              # 开发模式：热更新，前端跑在 5173
```

- 管理员账号：`admin / 123456`（首次启动自动创建，生产环境请改密）
- 接口文档：http://localhost:8000/docs

## ⚙️ 配置说明

```ini
# 数据库：留空用 PostgreSQL，填 sqlite 串则本地免装库
DATABASE_URL=sqlite+aiosqlite:///./rag.db

# 默认 LLM 提供方：deepseek | qwen | glm
DEFAULT_LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-xxx
DEEPSEEK_BASE_URL=https://api.deepseek.com/anthropic
QWEN_API_KEY=
GLM_API_KEY=

# Embedding / Rerank / 性能
EMBEDDING_MODEL=BAAI/bge-small-zh-v1.5
RERANK_ENABLED=false
RETRIEVAL_CACHE_TTL=600
RATE_LIMIT_PER_MINUTE=30
```

## ☁️ 部署

完整的 systemd + Nginx + PostgreSQL 部署步骤见 **[docs/deploy-linux.md](docs/deploy-linux.md)**（含 SSE 缓冲关闭、开机自启、HTTPS、备份）。

## 📁 项目结构

```
backend/
  app/
    core/      配置、安全、llm_provider 模型工厂、缓存/限流/日志、复习提示词
    api/       auth / documents / conversations / chat / stats / courses
    db/        引擎 / 会话 / 建表与轻量迁移
    models/    user / document / chunk / conversation / message
    schemas/   Pydantic 校验
    rag/       loaders / splitter / embeddings / vectorstore / bm25 / rerank / ocr
    services/  document_service（摄入）/ chat_service（混合检索+流式）
  tests/       pytest 单元测试
  eval/        RAGAS 评测脚本 + 样例评测集
frontend/
  src/
    views/     Login / Register / Chat / Profile / KnowledgeAdmin
    stores/    auth / llm / chat (Pinia)
    api/       axios 封装 + SSE 客户端
docs/
  deploy-linux.md       部署文档
  thesis-material.md    论文技术材料
```

## 💡 设计亮点

1. **混合检索 + RRF 融合**：语义检索与关键词检索互补，只利用排名融合（免调权），稳定优于单一向量检索
2. **可溯源引用**：回答与知识库片段一一对应，可回溯、可验证，契合教育场景对准确性的要求
3. **多模型可切换架构**：工厂模式统一封装三类 LLM 接口，前端实时切换
4. **文字层优先、OCR 兜底**：文字版 PDF 走快速路径，扫描件自动 OCR，兼顾效率与覆盖
5. **无外部依赖的工程化**：不依赖 Docker / Redis，缓存与限流进程内实现，Windows / Linux 同一套代码部署

## 📄 许可证

本项目仅用于学习与教学用途。请在 `.env` 中填写你自己的 API Key，切勿将含真实 Key 的 `.env` 提交到公开仓库。
