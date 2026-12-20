from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.models import CandidateEvidence
from infra.db.models import EvidenceEmbeddingRecord
from infra.embeddings.provider import EmbeddingProvider


@dataclass(frozen=True)
class EvidenceSnippet:
    evidence_id: str
    claim: str
    source_ref: str
    score: float


def index_evidence(
    *,
    session: Session,
    provider: EmbeddingProvider,
    evidence: CandidateEvidence,
) -> None:
    vector = provider.embed(evidence.claim)
    existing = session.scalar(
        select(EvidenceEmbeddingRecord).where(
            EvidenceEmbeddingRecord.evidence_id == evidence.id
        )
    )
    if existing:
        existing.claim = evidence.claim
        existing.source_ref = evidence.source_ref
        existing.embedding = vector
    else:
        session.add(
            EvidenceEmbeddingRecord(
                evidence_id=evidence.id,
                workspace_id=evidence.workspace_id,
                profile_version=evidence.profile_version,
                claim=evidence.claim,
                source_ref=evidence.source_ref,
                embedding=vector,
            )
        )
    session.commit()


def retrieve_evidence(
    *,
    session: Session,
    provider: EmbeddingProvider,
    workspace_id: str,
    profile_version: int,
    query: str,
    k: int = 5,
) -> list[EvidenceSnippet]:
    qvec = provider.embed(query)
    rows = session.scalars(
        select(EvidenceEmbeddingRecord).where(
            EvidenceEmbeddingRecord.workspace_id == workspace_id,
            EvidenceEmbeddingRecord.profile_version == profile_version,
        )
    ).all()
    scored: list[EvidenceSnippet] = []
    for row in rows:
        embedding = row.embedding or []
        if len(embedding) != len(qvec):
            continue
        score = sum(a * b for a, b in zip(qvec, embedding, strict=True))
        scored.append(
            EvidenceSnippet(
                evidence_id=row.evidence_id,
                claim=row.claim,
                source_ref=row.source_ref,
                score=score,
            )
        )
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:k]
