"""Hedef URL doğrulaması (SSRF koruması).

Kural: http/https dışındaki şemalar, kullanıcı bilgisi içeren URL'ler ve
özel / loopback / link-local / metadata adreslerine çözümlenen host'lar reddedilir.
Yalnızca açık izin listesindeki host'lar (yerel geliştirme) bu kontrolden muaftır.
"""

from __future__ import annotations

import ipaddress
import socket
from collections.abc import Callable, Iterable
from urllib.parse import urlsplit


class UnsafeTargetError(ValueError):
    """Hedef URL güvenlik kurallarını ihlal ediyor."""


_METADATA_HOSTS = {"metadata.google.internal", "metadata", "instance-data"}

Resolver = Callable[[str], Iterable[str]]


def _default_resolver(host: str) -> list[str]:
    infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    return [info[4][0] for info in infos]


def _is_forbidden_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        return _is_forbidden_ip(ip.ipv4_mapped)
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_target_url(
    url: str, allowlist: set[str], resolver: Resolver = _default_resolver
) -> str:
    """URL güvenliyse normalize edilmiş halini döndürür, değilse `UnsafeTargetError` fırlatır."""
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"}:
        raise UnsafeTargetError("yalnızca http ve https desteklenir")
    if parts.username or parts.password:
        raise UnsafeTargetError("URL içinde kullanıcı bilgisi kabul edilmez")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        raise UnsafeTargetError("host eksik")

    if host in allowlist:
        return parts.geturl()

    if host in _METADATA_HOSTS:
        raise UnsafeTargetError("bulut metadata adresi engellendi")

    try:
        addresses = [ipaddress.ip_address(host)]
    except ValueError:
        try:
            addresses = [ipaddress.ip_address(a.split("%", 1)[0]) for a in resolver(host)]
        except OSError as exc:
            raise UnsafeTargetError(f"host çözümlenemedi: {host}") from exc
        if not addresses:
            raise UnsafeTargetError(f"host çözümlenemedi: {host}") from None

    for ip in addresses:
        if _is_forbidden_ip(ip):
            raise UnsafeTargetError(
                f"{host} iç ağ adresine çözümleniyor ({ip}); izin listesine eklenmedikçe engellenir"
            )
    return parts.geturl()
