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


def test_embedding_evidence():
    from job_service.matching import match_evidence

    assert not match_evidence("Kubernetes", [], similarity=lambda a, b: 1.0).matched
    result = match_evidence(
        "desenvolvimento de APIs", ["criei interfaces de programação"], similarity=lambda a, b: 0.9
    )
    assert result.matched and result.reason == "criei interfaces de programação"
    assert not match_evidence("Docker", ["Python"], similarity=lambda a, b: 0.2).matched


def test_evidence_coverage(tmp_path):
    from job_service.requirements import Requirements
    from job_service.scoring import score_job

    config = tmp_path / "matching.yaml"
    config.write_text(
        "weights:\n  required_skill: 4\n  nice_to_have: 1\n"
        "  role: 2\n  seniority: 1\n  work_model: 1\n"
    )
    score = score_job(
        Requirements(required=["Java"], preferred=["Docker"], available=True),
        ["Java", "Desenvolvedor backend"],
        role="Desenvolvedor backend",
        seniority="sênior",
        work_model="remoto",
        partial=True,
        config_path=config,
    )
    assert score["coverage"] == 0.6667
    assert [item["requirement"] for item in score["matched"]] == ["Java", "Desenvolvedor backend"]
    assert [item["requirement"] for item in score["gaps"]] == ["Docker", "sênior", "remoto"]
    assert len(score["justifications"]) == 5
    assert score["message"] == "comparação incompleta"
    assert score["score_label"] == "Cobertura de evidências"
