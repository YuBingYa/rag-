"""扫描版 PDF 的 OCR 文字提取（RapidOCR + PyMuPDF）。

扫描版 PDF 没有文字层，PyPDFLoader 提取为空，此时回退到本模块：
用 PyMuPDF 把每页渲染成图片，再用 RapidOCR（中文识别）逐页识别。
"""
from typing import Any

from langchain_core.documents import Document

_engine = None


def get_ocr_engine() -> Any:
    """惰性加载 RapidOCR（模型较大，首次调用才加载，全局复用）。"""
    global _engine
    if _engine is None:
        from rapidocr_onnxruntime import RapidOCR

        _engine = RapidOCR()
    return _engine


def ocr_pdf_to_documents(path: str, dpi: int = 150) -> list[Document]:
    """把 PDF 每页渲染成图片并 OCR，返回带 page 元数据的 Document 列表。"""
    import pymupdf as fitz  # PyMuPDF

    engine = get_ocr_engine()
    pdf = fitz.open(path)
    documents: list[Document] = []

    total = pdf.page_count
    for i in range(total):
        page = pdf.load_page(i)
        png_bytes = page.get_pixmap(dpi=dpi).tobytes("png")
        result, _ = engine(png_bytes)
        lines = [item[1] for item in result] if result else []
        text = "\n".join(lines)
        documents.append(
            Document(
                page_content=text,
                metadata={"page": i + 1, "source": path, "ocr": True},
            )
        )

    pdf.close()
    return documents
