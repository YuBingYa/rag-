from app.services.chat_service import _build_context, _rrf_fuse


def test_rrf融合去重且共同命中排第一():
    # a 里 "x" 排第 1，b 里 "x" 排第 2 → 两路都命中 "x"，融合后得分最高
    result = _rrf_fuse(["x", "y"], ["z", "x"])
    assert result[0] == "x"
    assert len(result) == 3
    assert set(result) == {"x", "y", "z"}


def test_rrf融合空列表():
    assert _rrf_fuse([], []) == []


def test_build_context带编号和来源():
    citations = [
        {"index": 1, "document_title": "讲义.pdf", "page": 3, "content": "栈是LIFO"},
        {"index": 2, "document_title": "实验.md", "page": None, "content": "队列是FIFO"},
    ]
    ctx = _build_context(citations)
    assert "[1] (来源：讲义.pdf 第3页)" in ctx
    assert "[2] (来源：实验.md)" in ctx
    assert "栈是LIFO" in ctx
