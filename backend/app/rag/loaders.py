"""文档解析：支持 PDF / Word / Markdown / 文本。扫描版 PDF 自动回退 OCR。"""
from pathlib import Path

from langchain_core.documents import Document
from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader, TextLoader

ALLOWED_EXTS = {".pdf", ".docx", ".md", ".txt"}


def _load_pdf(path: str) -> list[Document]:
    """PDF 优先走文字层提取；扫描版（无文字层）自动回退 OCR。"""
    docs = PyPDFLoader(path).load()
    if docs and any((d.page_content or "").strip() for d in docs):
        return docs

    from app.rag.ocr import ocr_pdf_to_documents

    ocr_docs = ocr_pdf_to_documents(path)
    if not ocr_docs or all(not (d.page_content or "").strip() for d in ocr_docs):
        raise ValueError(
            "文档未提取到任何文字：PDF 既无文字层、OCR 也未识别出内容，"
            "请确认文件清晰度或换用文字版 PDF。"
        )
    return ocr_docs


def load_document(path: str) -> list[Document]:
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        return _load_pdf(path)
    if ext == ".docx":
        loader = Docx2txtLoader(path)
    elif ext in (".md", ".txt"):
        loader = TextLoader(path, encoding="utf-8")
    else:
        raise ValueError(f"不支持的文件类型: {ext}")

    docs = loader.load()
    if not docs:
        raise ValueError("文档内容为空")
    if all(not (d.page_content or "").strip() for d in docs):
        raise ValueError("文档未提取到任何文字，请检查文件内容。")
    return docs
