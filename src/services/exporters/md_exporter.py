from pathlib import Path

from domain.models import CandidateProfile, ResumeDraft

from .templates.model import build_resume_view_model
from .templates.sections import contacts, sections


def render_md(draft: ResumeDraft, profile: CandidateProfile | None = None) -> str:
    vm = build_resume_view_model(draft, profile)
    lines = ["# " + (vm.full_name or vm.target_role or "Currículo")]
    if vm.full_name and vm.target_role:
        lines.append(vm.target_role)
    if contacts(vm):
        lines.append(" | ".join(contacts(vm)))
    if vm.summary:
        lines.append(vm.summary)
    for title, items in sections(vm).items():
        lines.append("## " + title)
        lines.append("\n".join("- " + item.replace("\n", "  \n  ") for item in items))
    return "\n\n".join(lines) + "\n"


def export_md(draft: ResumeDraft, path: Path, profile: CandidateProfile | None = None) -> Path:
    path.write_text(render_md(draft, profile), encoding="utf-8")
    return path
