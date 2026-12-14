"""RAGAS 评测：对知识库问答系统的检索与生成质量做自动打分。

用法（在 backend 目录下，先 source/激活 venv）：
    python eval/ragas_eval.py [--provider deepseek] [--judge glm] [--dataset eval/qa_dataset.json]

产出：
    eval/ragas_report.json  每个样本的指标明细
    eval/ragas_report.md    均值汇总表（可直接贴进论文）

依赖：ragas==0.4.4（已装入主 venv）。
- 生成模型：走真实 RAG 链路（默认 deepseek，可 --provider 切换）；
- 评判 LLM：默认 GLM（OpenAI 兼容、便宜），经 LangchainLLMWrapper 接入。
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from ragas import EvaluationDataset, SingleTurnSample, evaluate  # noqa: E402
from ragas.embeddings.base import LangchainEmbeddingsWrapper  # noqa: E402
from ragas.llms.base import LangchainLLMWrapper  # noqa: E402
from ragas.metrics import (  # noqa: E402  # 0.4.x 旧指标仍可用（弃用警告可忽略）
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    Faithfulness,
)

from app.core.llm_provider import get_llm  # noqa: E402
from app.rag.embeddings import get_embeddings  # noqa: E402
from app.services.chat_service import build_messages, retrieve  # noqa: E402


def _content_str(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            (p.get("text", "") if isinstance(p, dict) else str(p)) for p in content
        )
    return str(content)


async def answer_question(question: str, provider: str) -> tuple[str, list[str]]:
    """走真实检索 + 生成链路，返回 (回答文本, 检索到的上下文列表)。"""
    citations = await retrieve(question)
    contexts = [c["content"] for c in citations]
    messages = build_messages(question, citations, history=[])
    llm = get_llm(provider, streaming=False)
    resp = await llm.ainvoke(messages)
    return _content_str(resp.content), contexts


async def run(dataset_path: Path, provider: str, judge: str) -> None:
    qa = json.loads(dataset_path.read_text(encoding="utf-8"))
    print(f"加载评测集：{len(qa)} 条，生成模型={provider}，评判模型={judge}\n")

    samples = []
    for i, item in enumerate(qa, 1):
        answer, contexts = await answer_question(item["question"], provider)
        print(f"[{i}/{len(qa)}] Q: {item['question']}")
        print(f"          A: {answer[:80]}")
        samples.append(
            SingleTurnSample(
                user_input=item["question"],
                retrieved_contexts=contexts,
                response=answer,
                reference=item["ground_truth"],
            )
        )

    judge_llm = LangchainLLMWrapper(get_llm(judge, streaming=False))
    embeddings = LangchainEmbeddingsWrapper(get_embeddings())

    metrics = [
        Faithfulness(),
        AnswerRelevancy(),
        ContextPrecision(),
        ContextRecall(),
    ]
    print("\n正在计算 RAGAS 指标（需多次调用评判 LLM，请稍候）...")
    result = evaluate(
        dataset=EvaluationDataset(samples=samples),
        metrics=metrics,
        llm=judge_llm,
        embeddings=embeddings,
    )
    df = result.to_pandas()

    detail = df.to_dict(orient="records")
    (BACKEND_DIR / "eval" / "ragas_report.json").write_text(
        json.dumps(detail, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )

    # 只对数值列（各指标得分）求均值，跳过 user_input/retrieved_contexts 等文本列
    metric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    means = {c: round(float(df[c].mean()), 4) for c in metric_cols}
    print("\n===== 指标均值 =====")
    for k, v in means.items():
        print(f"  {k}: {v}")

    md_lines = ["# RAGAS 评测结果", "", "| 指标 | 均值 |", "|---|---|"]
    for k, v in means.items():
        md_lines.append(f"| {k} | {v} |")
    md_lines += ["", "> 生成模型：%s；评判模型：%s；样本数：%d" % (provider, judge, len(qa))]
    (BACKEND_DIR / "eval" / "ragas_report.md").write_text(
        "\n".join(md_lines), encoding="utf-8"
    )
    print(f"\n已写出 eval/ragas_report.json / eval/ragas_report.md")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="deepseek", help="被测生成模型")
    ap.add_argument("--judge", default="glm", help="RAGAS 评判 LLM")
    ap.add_argument("--dataset", default="eval/qa_dataset.json")
    args = ap.parse_args()
    asyncio.run(run(Path(args.dataset), args.provider, args.judge))


if __name__ == "__main__":
    main()
