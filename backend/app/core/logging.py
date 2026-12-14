"""结构化日志：统一初始化 + 请求级 logger。

生产环境可将 stream 换成文件 / 采集器（ELK / Loki），格式保持一致。
"""
import logging
import sys


def setup_logging(level: str = "INFO") -> None:
    # Windows 控制台默认 GBK，强制 stdout 用 UTF-8，避免中文日志乱码
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
        force=True,
    )
    # 第三方库降噪，聚焦业务日志
    for noisy in ("httpx", "httpcore", "chromadb", "sentence_transformers", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


logger = logging.getLogger("rag")
