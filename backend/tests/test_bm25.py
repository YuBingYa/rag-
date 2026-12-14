from app.rag.bm25 import tokenize


def test_中文分词非空且拼接还原():
    text = "栈遵循后进先出的原则"
    tokens = tokenize(text)
    assert len(tokens) > 0
    # jieba 分词不含空格，拼接后应还原原文
    assert "".join(tokens) == text


def test_英文数字按词切分():
    assert tokenize("TCP 协议 2024") == ["tcp", "协议", "2024"]


def test_混合文本保留英文词():
    tokens = tokenize("栈 LIFO 队列")
    assert "lifo" in tokens


def test_空文本返回空列表():
    assert tokenize("") == []
