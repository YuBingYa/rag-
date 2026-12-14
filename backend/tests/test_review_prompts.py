from app.core.review_prompts import REVIEW_PROMPTS, get_review_prompt


def test_每个模式返回对应提示词():
    for mode, prompt in REVIEW_PROMPTS.items():
        assert get_review_prompt(mode) == prompt


def test_未知模式回退默认():
    assert get_review_prompt("not-exist") == REVIEW_PROMPTS["default"]


def test_空值回退默认():
    assert get_review_prompt(None) == REVIEW_PROMPTS["default"]
    assert get_review_prompt("") == REVIEW_PROMPTS["default"]


def test_大小写与空格兼容():
    assert get_review_prompt(" SUMMARY ") == REVIEW_PROMPTS["summary"]
