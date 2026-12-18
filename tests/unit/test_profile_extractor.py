from services.profile_extractor import extract_profile


def test_extract_profile_keeps_missing_fields_absent() -> None:
    text = """
Jane Doe
jane@example.com

Skills
- Python
- SQL
"""
    profile = extract_profile(profile_id="p1", workspace_id="w1", text=text)
    assert profile.contact.full_name == "Jane Doe"
    assert profile.contact.email == "jane@example.com"
    assert profile.contact.phone is None
    assert profile.experiences == []
    assert profile.education == []
    assert profile.certifications == []
    assert "Python" in profile.skills


def test_extract_profile_maps_basic_sections() -> None:
    text = """
John Smith
john@example.com

Summary
Backend engineer

Experience
- Developer at ACME

Education
- UFSC

Projects
- API Platform

Skills
Python, FastAPI

Languages
- English

Certifications
- AWS CCP
"""
    profile = extract_profile(profile_id="p2", workspace_id="w1", text=text)
    assert profile.summary == "Backend engineer"
    assert profile.experiences[0].company == "ACME"
    assert profile.education[0].institution == "UFSC"
    assert profile.projects[0].name == "API Platform"
    assert profile.skills == ["Python", "FastAPI"]
    assert profile.languages == ["English"]
    assert profile.certifications == ["AWS CCP"]
    assert profile.confirmed is False
