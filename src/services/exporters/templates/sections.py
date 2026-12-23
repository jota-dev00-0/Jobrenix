from .model import ResumeViewModel


def join(*values: str | None, sep: str = " – ") -> str:
    return sep.join(filter(None, values))


def contacts(vm: ResumeViewModel) -> list[str]:
    return [v for v in (vm.phone, vm.email, vm.linkedin, vm.github) if v]


def sections(vm: ResumeViewModel) -> dict[str, list[str]]:
    blocks = {
        "Formação": [
            join(join(e.institution, e.degree), join(e.start_date, e.end_date), sep="\n")
            for e in vm.education
        ],
        "Cursos": vm.courses,
        "Experiência": [
            join(
                join(e.role, e.company),
                join(e.start_date, e.end_date),
                e.description,
                *e.achievements,
                sep="\n",
            )
            for e in vm.experiences
        ],
        "Projetos": [
            join(
                join(p.name, p.description, ", ".join(p.technologies)),
                vm.github_links.get(p.name),
                sep="\n",
            )
            for p in vm.projects
        ],
        "Habilidades técnicas": vm.skills,
        "Idiomas": vm.languages,
        "Habilidades Interpessoais": vm.soft_skills,
    }
    return {key: items for key, items in blocks.items() if items}
