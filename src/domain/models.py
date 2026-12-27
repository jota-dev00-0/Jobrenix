from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_serializer

from .enums import ApplicationStatus, EvidenceSourceType, JobVerificationStatus, ValidationStatus


class Contact(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    linkedin: str | None = None
    github: str | None = None


class Experience(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company: str
    role: str
    start_date: str | None = None
    end_date: str | None = None
    description: str | None = None
    achievements: list[str] = Field(default_factory=list)


class Education(BaseModel):
    model_config = ConfigDict(extra="forbid")

    institution: str
    degree: str | None = None
    start_date: str | None = None
    end_date: str | None = None


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    evidence_ref: str | None = None


class CandidateProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    version: int = 1
    confirmed: bool = False
    contact: Contact = Field(default_factory=Contact)
    summary: str | None = None
    experiences: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class CandidateEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    profile_version: int
    claim: str = Field(min_length=1)
    source_type: EvidenceSourceType
    source_ref: str = Field(min_length=1)
    verified: bool = False


class Job(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    source: str
    source_url: HttpUrl | None = None
    collected_at: datetime
    title: str
    company: str | None = None
    location: str | None = None
    description: str | None = None
    requirements: list[str] = Field(default_factory=list)
    status: JobVerificationStatus = JobVerificationStatus.UNVERIFIED
    dedupe_key: str
    raw_metadata: dict[str, Any] = Field(default_factory=dict)

    publisher: str | None = None
    published_at: datetime | None = None
    date_precision: Literal["exact", "approximate", "updated"] | None = None
    apply_url: str | None = None
    analysis_json: dict[str, Any] | None = None

    def model_post_init(self, __context: Any) -> None:
        legacy = self.raw_metadata.get("posted_at")
        if "published_at" not in self.model_fields_set and isinstance(legacy, str):
            try:
                self.published_at = datetime.fromisoformat(legacy)
            except ValueError:
                pass

    @field_serializer("published_at", when_used="json")
    def serialize_publication(self, value: datetime | None) -> str | None:
        return value.isoformat() if value else None


class MatchAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    job_id: str
    profile_version: int
    score: float
    matched: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    justifications: list[str] = Field(default_factory=list)


class ResumeContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = None
    phone: str | None = None
    email: str | None = None
    linkedin: str | None = None
    github: str | None = None
    target_role: str | None = None
    summary: str | None = None
    experiences: list[Experience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class ResumeDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    profile_version: int
    job_id: str
    skill_name: str
    skill_version_hash: str
    content: ResumeContent
    evidence_refs: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    validation_status: ValidationStatus = ValidationStatus.PENDING
    approved: bool = False


class ExportedDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    draft_id: str
    format: Literal["pdf", "md", "docx"]
    path: str
    sha256: str
    created_at: datetime


class ApplicationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    job_id: str
    status: ApplicationStatus = ApplicationStatus.SAVED
    notes: str | None = None


class ToolExecution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    tool: str
    status: Literal["success", "error", "skipped"]
    parameters: dict[str, Any] = Field(default_factory=dict)
    result_summary: str | None = None
    error: str | None = None


class SkillExecution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    workspace_id: str
    skill_name: str
    skill_version_hash: str
    schema_version: str
    status: Literal["success", "error"]
    references: dict[str, str] = Field(default_factory=dict)
    error: str | None = None
