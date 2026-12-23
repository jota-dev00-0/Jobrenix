from __future__ import annotations

import re

from domain.models import CandidateProfile, Contact, Education, Experience, Project

SECTION_ALIASES = {
    "summary": ["summary", "resumo", "perfil", "objetivo", "objective", "sobre", "about",
                "perfil profissional"],
    "experience": ["experience", "experiência", "experiencia", "professional experience",
                   "experiência profissional", "experiencia profissional"],
    "education": ["education", "formação", "formacao", "academic", "formação acadêmica",
                  "formacao academica"],
    "skills": ["skills", "habilidades", "tecnologias", "tech skills", "hard skills",
               "competências", "competencias", "habilidades técnicas", "habilidades tecnicas"],
    "soft_skills": ["habilidades interpessoais (soft skills)",
               "habilidades interpessoais", "soft skills"],
    "projects": ["projects", "projetos", "projetos pessoais", "portfolio", "portfólio"],
    "languages": ["languages", "idiomas", "idioma", "línguas", "linguas"],
    "certifications": ["certifications", "certificações", "certificacoes", "certificados",
                       "cursos", "courses", "formação complementar", "formacao complementar"],
}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")
DATE_RANGE_RE = re.compile(
    r"(\d{2}/\d{4}|\d{4})\s*(?:até|a|-|–|—)\s*(\d{2}/\d{4}|\d{4}|atual|current|presente|cursando)",
    re.IGNORECASE,
)
SINGLE_DATE_RE = re.compile(r"\b(\d{2}/\d{4}|\d{4})\b")
URL_RE = re.compile(r"https?://\S+|github\.com/\S+", re.IGNORECASE)

KNOWN_TECH = [
    "Java", "Spring", "Spring Boot", "Kafka", "Python", "FastAPI", "TypeScript",
    "JavaScript", "React", "Node.js", "Node", "PostgreSQL", "MySQL", "MongoDB",
    "Redis", "AWS", "Docker", "Kubernetes", "Git", "GitHub", "HTML", "CSS",
    "Tailwind", "SQL", "REST", "GraphQL", "gRPC", "RabbitMQ", "Linux", "Go",
    "C#", ".NET", "Angular", "Vue", "Next.js", "Django", "Flask", "Terraform",
    "GCP", "Azure", "S3", "Lambda", "Flyway", "SSE", "WebSockets", "Binance",
    "RAG", "LLM", "Groq", "Gemini", "OpenRouter",
]


def _find_section_lines(text: str) -> dict[str, list[str]]:
    lines = [line.strip() for line in text.splitlines()]
    current: str | None = None
    buckets: dict[str, list[str]] = {k: [] for k in SECTION_ALIASES}
    for line in lines:
        if not line:
            continue
        low = line.lower().strip(": ").strip()
        matched = None
        for section, aliases in SECTION_ALIASES.items():
            if low in aliases:
                matched = section
                break
        if matched:
            current = matched
            continue
        # also detect inline heading embedded in a line like "Objetivo: ..." / "Habilidades:"
        if ":" in line:
            head = line.split(":", 1)[0].lower().strip(" -*•")
            for section, aliases in SECTION_ALIASES.items():
                if head in aliases:
                    current = section
                    rest = line.split(":", 1)[1].strip()
                    if rest:
                        buckets.setdefault(current, []).append(rest)
                    matched = section
                    break
            if matched:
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


def _normalize_heading(value: str) -> str:
    return value.lower().strip(": ").strip()


def _is_noise_item(value: str, *, section: str) -> bool:
    low = _normalize_heading(value)
    noise = {
        "tech skills", "hard skills", "soft skills", "habilidades interpessoais (soft skills)",
        "habilidades interpessoais", "idioma", "idiomas", "cursos", "courses",
        "certificações", "certificacoes",
    }
    if low in noise:
        return True
    if section == "skills" and low in {"linguagens", "ferramentas"}:
        return True
    return False


def _split_skill_line(line: str) -> list[str]:
    # split by | ; and bullet-like commas when line looks like a list
    parts = re.split(r"\s*[|;•]\s*", line)
    out: list[str] = []
    for part in parts:
        clean = part.strip(" -")
        if clean:
            out.append(clean)
    return out


def _extract_languages(items: list[str]) -> list[str]:
    langs: list[str] = []
    for item in items:
        # "Inglês: Intermediário | Espanhol: Intermediário"
        for part in re.split(r"\s*[|;•]\s*", item):
            clean = part.strip(" -")
            if not clean:
                continue
            if _is_noise_item(clean, section="languages"):
                continue
            # keep "Idioma: X" form out, but keep "Inglês: Intermediário"
            low = _normalize_heading(clean)
            if low in {"idioma", "idiomas"}:
                continue
            langs.append(clean)
    return langs


def _parse_date_range(text: str) -> tuple[str | None, str | None]:
    m = DATE_RANGE_RE.search(text)
    if m:
        end = m.group(2)
        if end.lower() in {"cursando", "atual", "current", "presente"}:
            end = None
        return m.group(1), end
    years = SINGLE_DATE_RE.findall(text)
    if len(years) >= 2:
        return years[0], years[1]
    if len(years) == 1 and any(
        k in text.lower() for k in ["cursando", "atual", "current", "presente"]
    ):
        return years[0], None
    return None, None


def _looks_like_date_only(text: str) -> bool:
    stripped = text.strip("() ").strip()
    if DATE_RANGE_RE.search(stripped):
        remainder = DATE_RANGE_RE.sub("", stripped).strip("() -–—")
        return len(remainder) <= 20
    return False


def _parse_education_items(lines: list[str]) -> list[Education]:
    items = _split_items(lines)
    entries: list[Education] = []
    pending: Education | None = None
    for item in items:
        if _is_noise_item(item, section="education"):
            continue
        if _looks_like_date_only(item):
            start, end = _parse_date_range(item)
            if pending is not None:
                pending = Education(
                    institution=pending.institution,
                    degree=pending.degree,
                    start_date=start or pending.start_date,
                    end_date=end or pending.end_date,
                )
                entries[-1] = pending
            continue

        # Try split "Institution - Degree" or "Degree - Institution"
        degree = None
        institution = item
        # common: "Universidade X - Engenharia de Software"
        if " - " in item:
            parts = [p.strip() for p in item.split(" - ") if p.strip()]
            if len(parts) == 2:
                left, right = parts
                uni_keys = ["universidade", "faculdade", "instituto", "school", "college"]
                if any(k in left.lower() for k in uni_keys):
                    institution, degree = left, right
                elif any(k in right.lower() for k in uni_keys):
                    degree, institution = left, right
                else:
                    # e.g. "Bacharelado em X - Universidade Y"
                    institution, degree = left, right
        start, end = _parse_date_range(item)
        if degree:
            degree = degree.strip().rstrip(".")
        institution = institution.strip().rstrip(".")
        pending = Education(institution=institution, degree=degree, start_date=start, end_date=end)
        entries.append(pending)
    return entries


def _parse_certifications(items: list[str]) -> list[str]:
    certs: list[str] = []
    for item in items:
        if _is_noise_item(item, section="certifications"):
            continue
        certs.append(item)
    return certs


def _extract_technologies(text: str) -> list[str]:
    found: list[str] = []
    lower = text.lower()
    for tech in KNOWN_TECH:
        token = tech.lower()
        # word boundary-ish match; allow symbols like C#, .NET, Node.js
        pattern = r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])"
        if re.search(pattern, lower, re.IGNORECASE):
            if tech not in found:
                found.append(tech)
    return found


def _clean_project_name(text: str) -> str:
    name = text.strip()
    # "Pix Flow - descrição..." -> keep left side as name when it's shortish
    if " - " in name:
        left, _right = name.split(" - ", 1)
        if 2 <= len(left.strip()) <= 60:
            name = left.strip()
    # trim trailing punctuation
    return name.strip(" :")


def _extract_project_url(text: str) -> str | None:
    m = URL_RE.search(text)
    if m:
        return m.group(0).rstrip(".,)")
    m2 = re.search(r"github\.com/[\w./-]+", text, re.IGNORECASE)
    if m2:
        return "https://" + m2.group(0).rstrip(".,)")
    return None


def _parse_projects(lines: list[str]) -> list[Project]:
    items = _split_items(lines)
    projects: list[Project] = []
    current: dict[str, object] | None = None

    def flush() -> None:
        nonlocal current
        if not current:
            return
        desc_parts = current.get("desc_parts")
        parts = desc_parts if isinstance(desc_parts, list) else []
        desc = " ".join(str(p) for p in parts).strip()
        name = _clean_project_name(str(current["name"]))
        if not desc:
            desc = name
        techs = _extract_technologies(desc + " " + name)
        url = current.get("url")
        projects.append(
            Project(
                name=name[:120],
                description=desc,
                technologies=techs,
                evidence_ref=str(url) if url else None,
            )
        )
        current = None

    for item in items:
        if _is_noise_item(item, section="projects"):
            continue
        url = _extract_project_url(item)
        is_github_label = item.lower().startswith(("github -", "gitlab -", "bitbucket -"))
        looks_like_repo_ref = bool(
            re.search(r"github\.com/[\w-]+/[\w.-]+", item, re.IGNORECASE)
        ) or is_github_label
        is_url_onlyish = (
            bool(url) and item.lower().startswith(("http", "github.com", "gitlab.com"))
        ) or is_github_label

        if current is not None and (is_url_onlyish or looks_like_repo_ref):
            # attach URL/evidence to current project; avoid creating a fake project
            if url and not current.get("url"):
                current["url"] = url
            elif looks_like_repo_ref and not current.get("url"):
                # build url from slug-like "GitHub - owner/repo: ..."
                m = re.search(r"([\w-]+/[\w.-]+)", item)
                if m and "/" in m.group(1):
                    current["url"] = "https://github.com/" + m.group(1).rstrip(".,)")
            # keep useful non-url text (rare) but skip pure repo refs
            extra = re.sub(r"github\.com/[\w./-]+", "", item, flags=re.IGNORECASE)
            extra = re.sub(r"^[Gg]it[Hh]ub\s*-\s*", "", extra).strip(" -–—:•")
            extra = URL_RE.sub("", extra).strip(" -–—:•")
            if extra and len(extra) > 45 and not re.match(r"^[\w.-]+/[\w.-]+$", extra):
                current["desc_parts"].append(extra)  # type: ignore[attr-defined]
            continue

        is_continuation = bool(current) and (
            item.startswith(("(", "["))
            or (item[:1].islower())
            or item.lower().startswith(("apenas ", "com ", "usando ", "e ", "para "))
        )
        if is_continuation and current is not None:
            current["desc_parts"].append(item)  # type: ignore[attr-defined]
            if url and not current.get("url"):
                current["url"] = url
            continue

        # new project
        flush()
        current = {"name": item, "desc_parts": [item], "url": url}

    flush()
    return projects


def extract_profile(*, profile_id: str, workspace_id: str, text: str) -> CandidateProfile:
    buckets = _find_section_lines(text)
    all_text = "\n".join(text.splitlines())
    email = EMAIL_RE.search(all_text)
    phone = PHONE_RE.search(all_text)
    github = re.search(
        r"(?<![\w./@-])(?:https?://)?(?:www\.)?github\.com/[\w-]+/?(?=$|[\s|,;)])",
        text, re.IGNORECASE,
    )
    linkedin = re.search(
        r"(?<![\w./@-])(?:https?://)?(?:www\.)?linkedin\.com/in/[\w-]+/?(?=$|[\s|,;)])",
        text, re.IGNORECASE,
    )
    name = None
    for line in [entry.strip() for entry in text.splitlines() if entry.strip()][:3]:
        if EMAIL_RE.search(line) or "@" in line or URL_RE.search(line) or "linkedin.com/" in line:
            continue
        low = line.lower().strip(": ")
        if low in {a for aliases in SECTION_ALIASES.values() for a in aliases}:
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

    education = _parse_education_items(buckets.get("education", []))

    # Certifications: from certifications bucket + course-like lines that leaked into education
    cert_items = _split_items(buckets.get("certifications", []))
    # also rescue "curso" lines that may have stayed in education raw
    for item in _split_items(buckets.get("education", [])):
        if _is_noise_item(item, section="education"):
            continue
        if _looks_like_date_only(item):
            continue
        # course-like: contains provider/hours markers
        low = item.lower()
        cert_keys = [
            "horas", "hours", "certificado", "certificate", "curso", "bootcamp", "formação",
        ]
        degree_keys = [
            "universidade",
            "faculdade",
            "instituto",
            "bachelor",
            "mestrado",
            "doutorado",
            "graduação",
        ]
        if any(k in low for k in cert_keys) and not any(k in low for k in degree_keys):
            cert_items.append(item)
            # remove from education if it was added
            education = [e for e in education if e.institution != item and e.degree != item]

    certifications = _parse_certifications(cert_items)

    projects = _parse_projects(buckets.get("projects", []))

    raw_skill_items = _split_items(buckets.get("skills", []))
    skills: list[str] = []
    lang_items: list[str] = list(_split_items(buckets.get("languages", [])))
    for item in raw_skill_items:
        low = _normalize_heading(item)
        if low in {"idioma", "idiomas", "línguas", "linguas"}:
            continue
        # language line leaked into skills
        lang_markers = [
            "inglês", "ingles", "espanhol", "português", "portugues", "english", "spanish",
        ]
        level_markers = [
            "intermedi", "fluente", "nativo", "básico", "basico", "avançado", "avancado",
        ]
        has_level = any(k in low for k in level_markers)
        if any(k in low for k in lang_markers) and (":" in item or has_level):
            lang_items.extend(_split_skill_line(item))
            continue
        if _is_noise_item(item, section="skills"):
            continue
        for part in _split_skill_line(item):
            if _is_noise_item(part, section="skills"):
                continue
            skills.append(part)

    # allow comma-separated single line
    if len(skills) == 1 and "," in skills[0]:
        skills = [s.strip() for s in skills[0].split(",") if s.strip()]

    languages = _extract_languages(lang_items)
    # fallback: scan all text for common language patterns if none found
    if not languages:
        for item in raw_skill_items:
            if any(
                k in item.lower()
                for k in ["inglês", "ingles", "espanhol", "português", "portugues"]
            ):
                languages.extend(_extract_languages([item]))

    summary_lines = _split_items(buckets.get("summary", []))
    summary = " ".join(summary_lines) if summary_lines else None

    return CandidateProfile(
        id=profile_id,
        workspace_id=workspace_id,
        contact=Contact(
            full_name=name,
            github=github.group() if github else None,
            linkedin=linkedin.group() if linkedin else None,
            email=email.group(0) if email else None,
            phone=phone.group(0) if phone else None,
        ),
        summary=summary,
        experiences=experiences,
        education=education,
        projects=projects,
        skills=skills,
        soft_skills=[
            part for item in _split_items(buckets["soft_skills"])
            for part in _split_skill_line(item.replace(",", "|"))
        ],
        languages=languages,
        certifications=certifications,
        confirmed=False,
    )
