from langchain_core.documents import Document

from app.rag.splitter import split_documents


def test_长文本被切分多块():
    text = "这是第1句。" * 200  # 约 1200 字，超过 chunk_size=800
    docs = split_documents([Document(page_content=text, metadata={})])
    assert len(docs) > 1


def test_短文本保持一块():
    text = "简短内容"
    docs = split_documents([Document(page_content=text, metadata={})])
    assert len(docs) == 1
    assert docs[0].page_content == text
