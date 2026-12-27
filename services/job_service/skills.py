import re
import unicodedata

ALIASES = {"js": "javascript", "postgres": "postgresql"}


def normalize(value: str) -> str:
    value = "".join(
        c for c in unicodedata.normalize("NFKD", value.casefold()) if not unicodedata.combining(c)
    )
    for alias, canonical in ALIASES.items():
        value = re.sub(rf"(?<![\w+#]){re.escape(alias)}(?![\w+#])", canonical, value)
    return " ".join(value.split())


def competence(requirement: str) -> str:
    value = normalize(requirement).strip(" .:;-")
    return re.sub(
        r"^(?:(?:experiencia|conhecimento|conhecimentos|proficiencia|dominio|experience|knowledge)"
        r"\s+(?:com|em|de|with|in|of)\s+)+",
        "",
        value,
    )


def supports(claim: str, requirement: str) -> bool:
    target = competence(requirement)
    if not target:
        return False
    return bool(re.search(rf"(?<![\w+#]){re.escape(target)}(?![\w+#])", normalize(claim)))
