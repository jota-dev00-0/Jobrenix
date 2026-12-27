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
