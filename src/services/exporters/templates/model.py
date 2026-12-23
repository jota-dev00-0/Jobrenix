import re
from dataclasses import dataclass

from domain.models import (
    CandidateProfile,
    Contact,
    Education,
    Experience,
    Project,
    ResumeContent,
    ResumeDraft,
)


@dataclass(frozen=True)
class ResumeViewModel:
    full_name: str | None
    phone: str | None
    email: str | None
    linkedin: str | None
    github: str | None
    target_role: str | None
    summary: str | None
    objective_levels: list[str]
    experiences: list[Experience]
    projects: list[Project]
    education: list[Education]
    courses: list[str]
    skills: list[str]
    soft_skills: list[str]
    languages: list[str]
    github_links: dict[str, str]


def build_resume_view_model(
    draft: ResumeDraft, profile: CandidateProfile | None = None
) -> ResumeViewModel:
    content = draft.content
    contact: Contact | ResumeContent = content
    if profile and profile.confirmed:
        if profile.workspace_id != draft.workspace_id or profile.version != draft.profile_version:
            raise ValueError("Profile does not match draft workspace and version")
        contact = profile.contact
    levels = re.findall(
        r"\b(?:est[áa]gio|trainee|j[úu]nior|pleno|s[êe]nior)\b",
        content.target_role or "",
        re.IGNORECASE,
    )
    return ResumeViewModel(
        full_name=contact.full_name,
        phone=contact.phone,
        email=contact.email,
        linkedin=contact.linkedin,
        github=contact.github,
        target_role=content.target_role,
        summary=content.summary,
        objective_levels=[level.upper() for level in levels],
        experiences=content.experiences,
        projects=content.projects,
        education=content.education,
        courses=content.certifications,
        skills=content.skills,
        soft_skills=content.soft_skills,
        languages=content.languages,
        github_links={
            project.name: project.evidence_ref
            for project in content.projects
            if project.evidence_ref
            and re.fullmatch(
                r"https?://(?:www\.)?github\.com/[\w-]+/[\w.-]+/?", project.evidence_ref, re.I
            )
        },
    )
