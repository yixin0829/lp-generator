"""Tests for the rate-limit key."""

import pytest
from starlette.requests import Request

from app.core import security
from app.core.config import Settings


def _request(headers: dict[str, str], peer: str = "10.0.0.1") -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/v1/feedback",
            "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
            "client": (peer, 1234),
        }
    )


@pytest.fixture
def require_key(mocker):
    settings = Settings(APP_ENV="test", API_KEY="secret", REQUIRE_API_KEY=True)
    mocker.patch.object(security, "get_config", return_value=settings)


@pytest.mark.usefixtures("require_key")
class TestRateLimitKey:
    def test_uses_client_ip_from_the_keyed_proxy(self):
        request = _request({"X-API-Key": "secret", "X-Client-IP": "203.0.113.7"})
        assert security.rate_limit_key(request) == "203.0.113.7"

    def test_ignores_client_ip_without_the_key(self):
        request = _request({"X-Client-IP": "203.0.113.7"})
        assert security.rate_limit_key(request) == "10.0.0.1"

    def test_ignores_client_ip_with_a_wrong_key(self):
        request = _request({"X-API-Key": "wrong", "X-Client-IP": "203.0.113.7"})
        assert security.rate_limit_key(request) == "10.0.0.1"

    def test_falls_back_to_peer_when_proxy_sends_no_client_ip(self):
        request = _request({"X-API-Key": "secret"})
        assert security.rate_limit_key(request) == "10.0.0.1"


def test_ignores_client_ip_when_api_key_is_not_required(mocker):
    settings = Settings(APP_ENV="test", REQUIRE_API_KEY=False)
    mocker.patch.object(security, "get_config", return_value=settings)
    request = _request({"X-API-Key": "", "X-Client-IP": "203.0.113.7"})
    assert security.rate_limit_key(request) == "10.0.0.1"
