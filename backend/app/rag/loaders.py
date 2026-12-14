"""文档解析：支持 PDF / Word / Markdown / 文本。"""
from pathlib import Path

from langchain_core.documents import Document
from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader, TextLoader

ALLOWED_EXTS = {".pdf", ".docx", ".md", ".txt"}


def load_document(path: str) -> list[Document]:
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        loader = PyPDFLoader(path)
    elif ext == ".docx":
        loader = Docx2txtLoader(path)
    elif ext in (".md", ".txt"):
        loader = TextLoader(path, encoding="utf-8")
    else:
        raise ValueError(f"不支持的文件类型: {ext}")

    docs = loader.load()
    if not docs:
        raise ValueError("文档内容为空")
    return docs
