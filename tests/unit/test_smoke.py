def test_scaffold_imports() -> None:
    import core
    import domain

    assert core.__name__ == "core"
    assert domain.__name__ == "domain"
