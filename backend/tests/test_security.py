from app.core.security import hash_password, verify_password


def test_密码哈希可验证():
    hashed = hash_password("123456")
    assert hashed != "123456"
    assert verify_password("123456", hashed)


def test_错误密码不通过():
    hashed = hash_password("abc123")
    assert not verify_password("wrong", hashed)


def test_相同密码生成不同盐值():
    h1 = hash_password("same")
    h2 = hash_password("same")
    assert h1 != h2
    assert verify_password("same", h1)
    assert verify_password("same", h2)
