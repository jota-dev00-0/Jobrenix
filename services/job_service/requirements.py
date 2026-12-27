from dataclasses import dataclass, field


@dataclass
class Requirements:
    required: list[str] = field(default_factory=list)
    preferred: list[str] = field(default_factory=list)
    available: bool = False
    message: str | None = None


def extract_requirements(description: str) -> Requirements:
    result = Requirements()
    section: list[str] | None = None
    for raw in description.splitlines():
        line = raw.strip().lstrip("-•* ").strip()
        heading, separator, remainder = line.partition(":")
        label = heading.casefold().strip()
        if label in {"requisitos", "requisitos obrigatórios", "qualificações", "requirements"}:
            section = result.required
            line = remainder.strip() if separator else ""
        elif label in {"diferenciais", "desejável", "desejáveis", "nice to have"}:
            section = result.preferred
            line = remainder.strip() if separator else ""
        elif separator or label in {"benefícios", "responsabilidades", "sobre a empresa"}:
            section = None
            line = ""
        if section is not None and line:
            section.append(line)
    result.available = bool(result.required or result.preferred)
    if not result.available:
        result.message = "análise indisponível"
    return result
