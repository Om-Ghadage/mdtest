from mdtest.compare import compare


def test_any_and_normalization() -> None:
    assert compare("hi <ANY>", "hi there\n")[0]
    assert not compare("a", "b")[0]
