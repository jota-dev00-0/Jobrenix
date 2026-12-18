from services.skill_loader import load_skill


def test_skill_loader_reads_version_and_hash() -> None:
    ref = load_skill("skills/career_resume_optimizer/SKILL.md")
    assert ref.name == "career_resume_optimizer"
    assert ref.version == "1.0.0"
    assert len(ref.sha256) == 64
    assert "Never invent facts" in ref.content
