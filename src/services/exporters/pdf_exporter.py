from pathlib import Path

from domain.models import CandidateProfile, ResumeDraft

from .templates.model import build_resume_view_model
from .templates.pdf_template import render_pdf


def export_pdf(draft: ResumeDraft, path: Path, profile: CandidateProfile | None = None) -> Path:
    return render_pdf(build_resume_view_model(draft, profile), path)
