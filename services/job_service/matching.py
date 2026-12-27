from collections.abc import Callable

from .skills import supports


class EvidenceMatch:
    def __init__(self, matched: bool, reason: str):
        self.matched = matched
        self.reason = reason


def match_evidence(
    requirement: str,
    evidence: list[str],
    *,
    similarity: Callable[[str, str], float] | None = None,
) -> EvidenceMatch:
    for claim in evidence:
        if supports(claim, requirement):
            return EvidenceMatch(True, claim)
    if similarity is not None:
        for claim in evidence:
            if similarity(claim, requirement) >= 0.85:
                return EvidenceMatch(True, claim)
    return EvidenceMatch(False, "sem evidência do perfil")
