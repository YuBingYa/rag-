---
name: unit-test
description: 为「课程知识库问答系统」的后端代码编写 pytest 单元测试、运行并给出测试报告。当用户说"写单元测试""跑测试""测试报告""测一下""有没有 bug""test"时使用。
---

# unit-test —— 单元测试（后端 pytest）

用 **pytest** 为后端 Python 代码编写并运行单元测试，最后给出一份「测试报告」。

## 一、工具与位置

- 测试工具：**pytest**（如果没装，先在 `backend/` 目录执行 `.venv/Scripts/python.exe -m pip install pytest`）。
- 测试文件统一放在 `backend/tests/` 目录，文件名以 `test_` 开头。
- 为了让测试能 `import app.xxx`，在 `backend/` 下放一个 `conftest.py`，内容：
  ```python
  import sys
  from pathlib import Path
  sys.path.insert(0, str(Path(__file__).resolve().parent))
  ```
- 优先测**纯逻辑**（不依赖数据库 / 网络 / 大模型的代码）。

## 二、运行测试

在 `backend/` 目录下执行：

- **跑一次并出报告**：`.venv/Scripts/python.exe -m pytest tests/ -v`
  （Windows；Linux 用 `.venv/bin/python -m pytest tests/ -v`）
- **只跑某个文件**：`.venv/Scripts/python.exe -m pytest tests/test_xxx.py -v`

## 三、编写测试（测什么）

在 `backend/tests/` 下新建 `test_xxx.py`，用 `def test_...()` 写用例、`assert` 做断言：

```python
from app.core.review_prompts import get_review_prompt

def test_未知模式回退默认():
    assert get_review_prompt("not-exist") == get_review_prompt("default")
```

给代码写测试前，先看这段代码「依赖什么」，优先挑这些**纯函数**来测：

1. **提示词** `backend/app/core/review_prompts.py`：`get_review_prompt()` 对 default/summary/recite/quiz 各返回对应提示词，未知模式回退 default。
2. **中文分词** `backend/app/rag/bm25.py` 的 `tokenize()`：中文/英文/数字混合文本切分是否正确。
3. **融合与排序** `backend/app/services/chat_service.py` 的 `_rrf_fuse()`：给定两路排名，返回去重且按 RRF 得分降序的结果；`_build_context()`：引用片段拼出的上下文带 `[n]` 编号。
4. **密码** `backend/app/core/security.py`：`hash_password()` 再 `verify_password()` 能通过、错密码不通过。
5. **分块** `backend/app/rag/splitter.py` 的 `split_documents()`：长文本能被切成多块、块大小不超过上限。

**不建议测的**（依赖重、成本高，跳过并说明原因即可）：

- Chroma 向量检索 / 混合检索全链路（需要本地向量库 + embedding 模型）。
- LLM 流式生成（需要真实 API Key、有费用）。
- 异步数据库读写、文件解析（需要真实文件/库）。
- Vue 前端组件（本项目前端未配置 vitest，先不测；用户想要再单独加）。

## 四、测试报告怎么看

pytest 结束会打印：

- 每个用例一行：`PASSED` / `FAILED`（失败会显示「断言失败：预期 vs 实际」和出错位置）。
- 结尾汇总：`x passed, y failed in z.xxs`，即「通过几个、失败几个」。

## 五、如何向用户报告（用大白话）

跑完后告诉用户：

1. 一共测了几个功能点、通过几个、失败几个。
2. 若有失败：指出**哪个文件、哪个用例、预期是什么、实际是什么**，并说明可能原因和修法。
3. 若全通过：明确说「全部通过 ✅」，并简单解释这些测试在保护哪些功能（比如「未知复习模式会回退到普通问答」「密码校验能区分对错」）。

## 六、注意事项

- 不要改 `backend/.env` 里的密钥。
- 不要为了测试去改业务逻辑；发现 bug 先向用户说明，再问要不要修。
- 测试文件统一放 `backend/tests/`，不要散落到源码目录。
- 如果用户想要「覆盖率报告」（测了多少代码的百分比），需要先装 `pytest-cov` 并加 `--cov` 参数——先问用户再动手。
