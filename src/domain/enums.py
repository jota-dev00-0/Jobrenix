from enum import StrEnum


class JobVerificationStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    UNVERIFIED = "unverified"


class ApplicationStatus(StrEnum):
    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEWING = "interviewing"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class ValidationStatus(StrEnum):
    PENDING = "pending"
    VALID = "valid"
    INVALID = "invalid"


class EvidenceSourceType(StrEnum):
    RESUME = "resume"
    USER_ANSWER = "user_answer"
    PROJECT = "project"
    CERTIFICATE = "certificate"
    INTEGRATION = "integration"
