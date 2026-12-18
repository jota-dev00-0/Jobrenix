import httpx

from infra.sources.base import JobSearchQuery
from infra.sources.brightdata import BrightDataSource
from infra.sources.radar import RadarEmpregosSource
from infra.sources.tavily import TavilySource


def test_tavily_not_configured() -> None:
    source = TavilySource(api_key=None)
    assert source.configured() is False


def test_tavily_search_maps_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("https://api.tavily.com/search")
        body = request.read().decode()
        assert "python" in body.lower()
        assert "secret" in body
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "Python Dev",
                        "url": "https://example.com/1",
                        "content": "desc",
                        "score": 0.9,
                    }
                ]
            },
        )

    source = TavilySource(api_key="secret", transport=httpx.MockTransport(handler))
    out = source.search(JobSearchQuery(role="Python", location="Remote", limit=5))
    assert out[0].source == "tavily"
    assert str(out[0].source_url) == "https://example.com/1"


def test_brightdata_search_maps_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer bkey"
        return httpx.Response(
            200,
            json={
                "jobs": [
                    {
                        "title": "Backend",
                        "url": "https://jobs.example/2",
                        "company": "Acme",
                    }
                ]
            },
        )

    source = BrightDataSource(api_key="bkey", transport=httpx.MockTransport(handler))
    out = source.search(JobSearchQuery(role="Backend"))
    assert out[0].company == "Acme"


def test_radar_search_maps_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["X-API-Key"] == "rkey"
        return httpx.Response(
            200,
            json={
                "vagas": [
                    {"titulo": "Dev", "url": "https://radar.example/3", "empresa": "X"}
                ]
            },
        )

    source = RadarEmpregosSource(api_key="rkey", transport=httpx.MockTransport(handler))
    out = source.search(JobSearchQuery(role="Dev"))
    assert out[0].title == "Dev"
    assert out[0].source == "radar_empregos"


def test_adapter_handles_invalid_payload_shape() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": []})

    source = TavilySource(api_key="secret", transport=httpx.MockTransport(handler))
    out = source.search(JobSearchQuery(role="Python"))
    assert out == []
