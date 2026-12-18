from __future__ import annotations

import re

from domain.models import CandidateProfile, Contact, Education, Experience, Project

SECTION_ALIASES = {
    "summary": ["summary", "resumo", "perfil"],
    "experience": ["experience", "experiência", "experiencia", "professional experience"],
    "education": ["education", "formação", "formacao", "academic"],
    "skills": ["skills", "habilidades", "tecnologias"],
    "projects": ["projects", "projetos"],
    "languages": ["languages", "idiomas"],
    "certifications": ["certifications", "certificações", "certificacoes"],
}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")


def _find_section_lines(text: str) -> dict[str, list[str]]:
    lines = [line.strip() for line in text.splitlines()]
    current: str | None = None
    buckets: dict[str, list[str]] = {k: [] for k in SECTION_ALIASES}
    for line in lines:
        if not line:
            continue
        low = line.lower().strip(":")
        matched = None
        for section, aliases in SECTION_ALIASES.items():
            if low in aliases:
                matched = section
                break
        if matched:
            current = matched
            continue
        if current is None:
            continue
        buckets.setdefault(current, []).append(line)
    return buckets


def _split_items(lines: list[str]) -> list[str]:
    items: list[str] = []
    for line in lines:
        clean = line.lstrip("-*• ").strip()
        if clean:
            items.append(clean)
    return items


def extract_profile(*, profile_id: str, workspace_id: str, text: str) -> CandidateProfile:
    buckets = _find_section_lines(text)
    all_text = "\n".join(text.splitlines())
    email = EMAIL_RE.search(all_text)
    phone = PHONE_RE.search(all_text)
    name = None
    for line in [entry.strip() for entry in text.splitlines() if entry.strip()][:3]:
        if EMAIL_RE.search(line) or "@" in line:
            continue
        if len(line.split()) <= 6 and not any(ch.isdigit() for ch in line):
            name = line
            break

    experiences = []
    for item in _split_items(buckets.get("experience", [])):
        # conservative: keep as role/company unknown split when possible
        if " at " in item.lower():
            role, company = re.split(r"\s+at\s+", item, maxsplit=1, flags=re.IGNORECASE)
            experiences.append(
                Experience(company=company.strip(), role=role.strip(), description=item)
            )
        elif " - " in item:
            left, right = item.split(" - ", 1)
            experiences.append(
                Experience(company=right.strip(), role=left.strip(), description=item)
            )
        else:
            experiences.append(Experience(company="Não informado", role=item, description=item))

    education = [
        Education(institution=item) for item in _split_items(buckets.get("education", []))
    ]
    projects = [
        Project(name=item, description=item) for item in _split_items(buckets.get("projects", []))
    ]
    skills = _split_items(buckets.get("skills", []))
    # allow comma-separated skills
    if len(skills) == 1 and "," in skills[0]:
        skills = [s.strip() for s in skills[0].split(",") if s.strip()]
    languages = _split_items(buckets.get("languages", []))
    certifications = _split_items(buckets.get("certifications", []))
    summary_lines = _split_items(buckets.get("summary", []))
    summary = " ".join(summary_lines) if summary_lines else None

    return CandidateProfile(
        id=profile_id,
        workspace_id=workspace_id,
        contact=Contact(
            full_name=name,
            email=email.group(0) if email else None,
            phone=phone.group(0) if phone else None,
        ),
        summary=summary,
        experiences=experiences,
        education=education,
        projects=projects,
        skills=skills,
        languages=languages,
        certifications=certifications,
        confirmed=False,
    )
