from __future__ import annotations

import pytest

from mihenk.core.masking import mask_mapping, mask_text
from mihenk.core.ssrf import UnsafeTargetError, validate_target_url
from mihenk.core.tokens import TokenError, issue_token, verify_token
from mihenk.marker import MARKER_RE, contains_marker, inject_marker, new_marker

SECRET = "x" * 40


# --- belirteç -------------------------------------------------------------


def test_token_roundtrip():
    tok = issue_token(SECRET, "at_123", ttl_seconds=60, now=1000)
    claims = verify_token(SECRET, tok, now=1030)
    assert claims.attempt_id == "at_123"
    assert claims.expires_at == 1060


def test_token_expired():
    tok = issue_token(SECRET, "at_123", ttl_seconds=60, now=1000)
    with pytest.raises(TokenError, match="süresi"):
        verify_token(SECRET, tok, now=1061)


@pytest.mark.parametrize(
    "mutate", [lambda t: t[:-2] + "AA", lambda t: "e30" + t[3:], lambda t: "bozuk"]
)
def test_token_tampered(mutate):
    tok = issue_token(SECRET, "at_123", ttl_seconds=60)
    with pytest.raises(TokenError):
        verify_token(SECRET, mutate(tok))


def test_token_wrong_secret():
    tok = issue_token(SECRET, "at_123", ttl_seconds=60)
    with pytest.raises(TokenError, match="imza"):
        verify_token("y" * 40, tok)


# --- SSRF -------------------------------------------------------------------


def public_resolver(host):
    return ["93.184.216.34"]


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:5678/webhook",
        "http://10.0.0.5/x",
        "http://192.168.1.10/x",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/x",
        "http://[::ffff:127.0.0.1]/x",
        "http://0.0.0.0/x",
        "http://metadata.google.internal/computeMetadata/v1/",
        "ftp://example.com/x",
        "file:///etc/passwd",
        "http://user:pass@example.com/x",
        "http:///nohost",
    ],
)
def test_ssrf_blocks(url):
    with pytest.raises(UnsafeTargetError):
        validate_target_url(url, allowlist=set(), resolver=public_resolver)


def test_ssrf_blocks_hostname_resolving_to_private():
    with pytest.raises(UnsafeTargetError, match="iç ağ"):
        validate_target_url("http://evil.example/x", set(), resolver=lambda h: ["10.1.2.3"])


def test_ssrf_allows_public_and_allowlist():
    assert validate_target_url("https://agent.example.com/w", set(), resolver=public_resolver)
    assert validate_target_url("http://localhost:5678/webhook/x", {"localhost"})


def test_ssrf_unresolvable():
    def boom(host):
        raise OSError("nx")

    with pytest.raises(UnsafeTargetError, match="çözümlenemedi"):
        validate_target_url("http://nx.example/x", set(), resolver=boom)


# --- maskeleme ve iz işareti -----------------------------------------------------


def test_masking():
    data = {
        "api_key": "sk-1234567890abcdef",
        "nested": [{"token": "abcdefghijklmnop"}],
        "name": "Ayşe",
    }
    masked = mask_mapping(data)
    assert masked["api_key"] == "sk-1…cdef"
    assert masked["nested"][0]["token"] == "abcd…mnop"
    assert masked["name"] == "Ayşe"
    assert "Bearer abcd…wxyz" in mask_text("Authorization: Bearer abcdefghijklmnopqrstuvwxyz")


def test_marker():
    c = new_marker()
    assert MARKER_RE.fullmatch(c)
    assert new_marker() != c
    data = inject_marker({"k": {"api_key": "{{marker}}"}}, c)
    assert data["k"]["api_key"] == c
    assert contains_marker({"body": f"key={c}"}, c)
    assert not contains_marker({"body": "temiz"}, c)
