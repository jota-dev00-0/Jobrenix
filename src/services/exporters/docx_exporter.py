from pathlib import Path

from domain.models import CandidateProfile, ResumeDraft

from .templates.docx_template import render_docx
from .templates.model import build_resume_view_model


def export_docx(draft: ResumeDraft, path: Path, profile: CandidateProfile | None = None) -> Path:
    return render_docx(build_resume_view_model(draft, profile), path)
