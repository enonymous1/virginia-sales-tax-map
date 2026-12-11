"""Link checker: extraction, classification, allowlist (fixtures)."""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

from check_links import check_url, extract_links, link_sources  # noqa: E402


def test_extract_links_real_sources():
    links = extract_links(link_sources())
    assert len(links) >= 40
    assert any("doe.virginia.gov" in url for url in links)
    assert all(url.startswith("https://") for url in links)


def test_check_url_classification():
    ok = check_url("https://example.com/", probe=lambda u, m: 200)
    assert ok["status"] == "ok"
    broken = check_url("https://example.com/gone", probe=lambda u, m: 404)
    assert broken["status"] == "broken"
    blocked = check_url(
        "https://www.doe.virginia.gov/page", probe=lambda u, m: 403
    )
    assert blocked["status"] == "blocked"
    # 403 elsewhere is still broken, not allowlisted.
    other = check_url("https://example.com/", probe=lambda u, m: 403)
    assert other["status"] == "broken"


def test_check_url_head_fallback():
    calls = []

    def probe(url, method):
        calls.append(method)
        return 405 if method == "HEAD" else 200

    assert check_url("https://example.com/", probe=probe)["status"] == "ok"
    assert calls == ["HEAD", "GET"]


def test_check_url_head_network_error_falls_back_to_get():
    import urllib.error

    def probe(url, method):
        if method == "HEAD":
            raise urllib.error.URLError("connection closed")
        return 200

    assert check_url("https://example.com/", probe=probe)["status"] == "ok"
