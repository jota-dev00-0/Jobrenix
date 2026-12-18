from __future__ import annotations

from pathlib import Path

from domain.models import ResumeDraft


def render_md(draft: ResumeDraft) -> str:
    c = draft.content
    lines = [f"# {c.target_role or 'Resume'}", "", c.summary or "", "", "## Skills"]
    lines.append(", ".join(c.skills) or "(none)")
    lines.extend(["", "## Experiences"])
    for exp in c.experiences:
        lines.append(f"- **{exp.role}** — {exp.company}")
        if exp.description:
            lines.append(f"  - {exp.description}")
        for b in exp.achievements:
            lines.append(f"  - {b}")
    if c.projects:
        lines.extend(["", "## Projects"])
        for p in c.projects:
            lines.append(f"- **{p.name}**")
            if p.description:
                lines.append(f"  - {p.description}")
            if p.technologies:
                lines.append(f"  - Tech: {', '.join(p.technologies)}")
    if draft.gaps:
        lines.extend(["", "## Gaps (no evidence)", *[f"- {g}" for g in draft.gaps]])
    if c.keywords:
        lines.extend(["", "## Keywords", ", ".join(c.keywords)])
    return "\n".join(lines).strip() + "\n"


def export_md(draft: ResumeDraft, path: Path) -> Path:
    path.write_text(render_md(draft), encoding="utf-8")
    return path
