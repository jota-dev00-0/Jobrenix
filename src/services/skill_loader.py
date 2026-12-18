from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SkillRef:
    name: str
    version: str
    path: str
    sha256: str
    content: str


def load_skill(path: str | Path) -> SkillRef:
    p = Path(path)
    content = p.read_text(encoding="utf-8")
    name = "career_resume_optimizer"
    version = "unknown"
    for line in content.splitlines():
        if line.lower().startswith("name:"):
            name = line.split(":", 1)[1].strip()
        if line.lower().startswith("version:"):
            version = line.split(":", 1)[1].strip()
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    return SkillRef(name=name, version=version, path=str(p), sha256=digest, content=content)
