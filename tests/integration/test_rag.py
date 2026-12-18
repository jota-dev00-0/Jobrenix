import os

import pytest

from domain.enums import EvidenceSourceType
from domain.models import CandidateEvidence
from infra.db.migrations.init_db import init_db
from infra.db.session import get_sessionmaker
from infra.embeddings.provider import LocalHashEmbeddingProvider
from services.rag import index_evidence, retrieve_evidence


@pytest.mark.integration
def test_rag_retrieves_relevant_workspace_evidence() -> None:
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("DATABASE_URL not set")
    init_db(url)
    provider = LocalHashEmbeddingProvider()
    Session = get_sessionmaker(url)
    with Session() as session:
        index_evidence(
            session=session,
            provider=provider,
            evidence=CandidateEvidence(
                id="e-rag-1",
                workspace_id="ws-rag",
                profile_version=1,
                claim="Developed Python FastAPI services",
                source_type=EvidenceSourceType.RESUME,
                source_ref="resume#exp1",
            ),
        )
        index_evidence(
            session=session,
            provider=provider,
            evidence=CandidateEvidence(
                id="e-rag-2",
                workspace_id="ws-rag",
                profile_version=1,
                claim="Managed social media campaigns",
                source_type=EvidenceSourceType.PROJECT,
                source_ref="project#marketing",
            ),
        )
        index_evidence(
            session=session,
            provider=provider,
            evidence=CandidateEvidence(
                id="e-rag-3",
                workspace_id="other-ws",
                profile_version=1,
                claim="Python expert",
                source_type=EvidenceSourceType.RESUME,
                source_ref="resume#x",
            ),
        )

        out = retrieve_evidence(
            session=session,
            provider=provider,
            workspace_id="ws-rag",
            profile_version=1,
            query="Python backend API",
            k=2,
        )
        assert out
        assert all(item.evidence_id != "e-rag-3" for item in out)
        assert out[0].evidence_id == "e-rag-1"
