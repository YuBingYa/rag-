---
name: security-audit
description: 检查「课程知识库问答系统」代码的安全隐患：敏感信息泄露、注入漏洞、认证与接口安全、前端 XSS 等。当用户说"安全检查""安全审计""有没有安全漏洞""security"时使用。
---

# security-audit —— 安全检查

只做一件事：扫描代码里的安全隐患，然后**用大白话出一份检查报告**。**不改动任何代码**。

## 一、检查什么（五类）

### 1. 敏感信息是否泄露在代码里

找代码里**写死**的密码、密钥、令牌等。重点搜索这些词：

`password`、`passwd`、`pwd`、`secret`、`api_key` / `apiKey`、`token`、`accessKey`、`privateKey`、`BEGIN PRIVATE KEY`、`Bearer`、`authorization`、`credential`、`sk-` 等。

判定：真密码/真密钥写进**源码或提交进 git**，算 🔴；变量名叫 `password` 但只是占位、或测试用的假值，算 🟡 说明一下即可。

> 本项目 API Key 放在 `backend/.env`（已 gitignore，不提交），这是**正确做法** ✅。但 `.env.example` 里必须是空的占位符，不能有真 key——逐一核对。

### 2. 注入类漏洞

- **SQL 注入**：把用户输入直接拼进 SQL 字符串（如 `"SELECT ... WHERE x = '" + input + "'"`）。本项目用 SQLAlchemy ORM（参数化查询），一般安全 ✅；但要留意用 `text()` 拼接的地方，确认拼接的是**常量**而不是用户输入。
- **命令注入**：Python 的 `os.system`、`subprocess`（尤其 `shell=True`）直接拼用户输入。
- **代码注入 / 危险执行**：`eval(`、`exec(`。
- **HTML 注入（XSS）**：前端 `v-html`、`innerHTML`、`document.write` 塞未经处理的内容。本项目 `Chat.vue` 用 `v-html` 渲染大模型回答（markdown）——这是真实风险点，重点核对有没有过滤 `<script>` 等危险标签。

### 3. 配置文件里的明文敏感信息

逐个看这些配置文件（存在才看）：`.env`、`.env.example`、`backend/.env.example`、`package.json`、其它 `*.config.*`。找明文密钥、明文密码、私钥等。

> 注意：`.env` 里**本地有真 key 是正常的**（它被 gitignore 了），关键是确认 `.gitignore` 确实忽略了它、且 `.env.example` 是空占位。依赖版本、`DATABASE_URL=sqlite...` 这类本地默认值**不是**敏感信息，不要误报。

### 4. 认证与接口安全（本项目特有，很重要）

逐一核对：

- **JWT**：`backend/app/core/security.py` —— `SECRET_KEY` 是否足够随机（生产不能是 `dev-secret-key...` 这种弱值）、token 是否有过期时间、签名算法（HS256 可以）。
- **密码哈希**：是否用 bcrypt 加盐（本项目 ✅）。
- **CORS**：`backend/app/main.py` 的 `allow_origins=["*"]` —— 生产环境应改成具体域名（🟡 常见风险点）。
- **限流**：问答接口是否有限流（本项目 `/api/chat` 有滑动窗口限流 ✅，可作为正面例子）。
- **文件上传**：`backend/app/api/documents.py` —— 是否校验文件类型（本项目校验扩展名 ✅）、文件名是否会导致路径穿越（本项目用 uuid 重命名 ✅）、有没有大小限制（本项目没限制，可标 🟡）。
- **越权访问**：会话/文档接口是否校验资源归属（本项目按 `user_id` 隔离 ✅）。

### 5. 其它常见隐患（加分项）

- 用 `random`/`Math.random()` 生成令牌/ID（若用于安全用途则不够随机）。
- 明文 `http://` 传输敏感数据。
- `print()` / `console.log` 打印敏感数据（API Key、token、用户隐私）。
- 日志里是否把 key/密码打出来了。

## 二、检查哪些文件

- 后端：`backend/app/` 下的 `.py`（尤其 `core/security.py`、`core/config.py`、`api/*`、`main.py`、`db/init_db.py`）。
- 前端：`frontend/src/` 下的 `.vue`、`.js`（尤其 `views/Chat.vue`、`api/*`）。
- 配置文件：`backend/.env`、`backend/.env.example`、`.gitignore`。
- **不查**：`node_modules/`、`dist/`、`.venv/`、`chroma_db/`、`uploads/`、`rag.db`、`package-lock.json`。
- 用户指定了文件/目录就只查那个；没指定就查上面全部。

## 三、检查步骤

1. 确定范围（默认查后端 + 前端业务代码 + 配置文件）。
2. 用 Grep 搜第一、二、五类的关键词（上面的英文词 + `sk-` + `v-html` + `exec`/`eval` + `subprocess` + `shell=True`），逐个看命中处是不是真问题。
3. Read 配置文件，找明文敏感信息（区分真密钥 vs 普通配置）。
4. Read `core/security.py`、`main.py`、`api/documents.py`，核对认证/接口安全项。
5. 把问题按严重程度分三档记下来。

## 四、怎么出报告（大白话）

按严重程度从高到低：

- 🔴 **高危（建议尽快处理）**：明文密码/密钥写进代码或提交 git；用户输入直接拼进命令/SQL/HTML；`v-html` 塞了完全未过滤的内容；token 无过期时间等。
- 🟡 **中低风险（了解并考虑）**：`allow_origins=["*"]`；`SECRET_KEY` 太弱；文件上传无大小限制；`random` 用于令牌等。
- 🟢 **没问题**：把做得对的点也列出来（比如本项目 `.env` 已 gitignore、bcrypt 加盐、ORM 参数化、问答有限流、文件上传校验扩展名 + uuid 重命名），让用户放心。

每一条问题写清四件事：

1. **哪个文件**、哪几行；
2. **问题是什么**；
3. **为什么有风险**（一句大白话，结合"课程知识库问答系统、本地开发 SQLite"的场景判断风险大小）；
4. **建议怎么改**（给方向即可，不直接改）。

最后总结：一共查了几个文件、发现几处问题、整体安全状况如何。

## 五、注意事项

- **只检查、只出报告，不改动任何代码**。用户明确要修时，再逐条说明后动手。
- 结合项目实际判断风险：这是**毕设项目**，本地开发用 SQLite、向量库本地持久化，有些风险（如 `allow_origins=["*"]`）在本地开发阶段可接受，但要如实说明"上线前要收紧"。
- 不把普通配置（依赖版本、本地默认数据库连接串、emoji 字符串等）误报成敏感信息。
- 报告用大白话，别堆术语。
- `.env` 里的真实 key 本身不是问题（它不进 git），重点确认它**不会被提交**。
