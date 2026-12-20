from services.skill_loader import load_skill


def test_skill_loader_reads_version_and_hash() -> None:
    ref = load_skill("skills/career_resume_optimizer/SKILL.md")
    assert ref.name == "career_resume_optimizer"
    assert ref.version  # "unknown" when frontmatter omits version
    assert len(ref.sha256) == 64
    content = ref.content.lower()
    assert "sem inventar fatos" in content or "não invente" in content
