from infra.sources.base import (
    JobSearchQuery,
    JobSourceResult,
    normalize_source_error,
    run_source_search,
    sanitize_parameters,
)


class FakeSource:
    name = "fake"

    def __init__(self, configured: bool = True, fail: Exception | None = None):
        self._configured = configured
        self._fail = fail

    def configured(self) -> bool:
        return self._configured

    def search(self, query: JobSearchQuery):
        if self._fail:
            raise self._fail
        return [
            JobSourceResult(
                source=self.name,
                source_url="https://example.com/job/1",
                title="Python Dev",
            )
        ]


def test_sanitize_parameters_redacts_sensitive_keys() -> None:
    params = sanitize_parameters({"role": "dev", "api_key": "secret", "Authorization": "Bearer x"})
    assert params["role"] == "dev"
    assert params["api_key"] == "***redacted***"
    assert params["Authorization"] == "***redacted***"


def test_run_source_search_skips_unconfigured() -> None:
    out = run_source_search(FakeSource(configured=False), JobSearchQuery(role="dev"))
    assert out.status == "skipped"
    assert out.error == "source_not_configured"


def test_run_source_search_handles_error() -> None:
    out = run_source_search(FakeSource(fail=TimeoutError("boom")), JobSearchQuery(role="dev"))
    assert out.status == "error"
    assert "TimeoutError" in (out.error or "")


def test_normalize_source_error_redacts_api_secrets() -> None:
    error = RuntimeError(
        "HTTPStatusError: 403 for url 'https://br.jooble.org/api/super-secret-key' "
        "and 'https://serpapi.com/search?api_key=another-secret' "
        "Authorization: Bearer token-secret"
    )
    normalized = normalize_source_error(error)
    assert "super-secret-key" not in normalized
    assert "another-secret" not in normalized
    assert "token-secret" not in normalized
    assert "<redacted>" in normalized


def test_run_source_search_success() -> None:
    out = run_source_search(FakeSource(), JobSearchQuery(role="dev"))
    assert out.status == "success"
    assert out.results[0].title == "Python Dev"
