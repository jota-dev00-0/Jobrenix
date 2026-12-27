from job_service.skills import supports


def test_skill_boundaries():
    assert not supports("JavaScript", "Java")
    assert not supports("JavaScript developer", "experiência com Java")
    assert supports("Java", "experiência com Java")
    assert supports("Desenvolvi APIs com Java.", "Java")
    assert supports("JS", "JavaScript")
    assert supports("Postgres", "PostgreSQL")
    assert supports("JavaScript", "JS")
    assert not supports("JavaScript", "")
    assert not supports("C++", "C")


def test_heading_requirements():
    from job_service.requirements import extract_requirements

    result = extract_requirements(
        "Requisitos:\n- Python\n- SQL\nDiferenciais:\n- AWS\nBenefícios:\n- Plano de saúde"
    )
    assert result.required == ["Python", "SQL"]
    assert result.preferred == ["AWS"]
    assert result.available and result.message is None
    empty = extract_requirements("Sobre a empresa: equipe de tecnologia")
    assert empty.required == [] and empty.preferred == []
    assert not empty.available and empty.message == "análise indisponível"
