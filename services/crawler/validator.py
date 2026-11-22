"""
URL validator with SSRF protection.

CRITICAL SECURITY: This module rejects all private/internal IP addresses
to prevent Server-Side Request Forgery (SSRF) attacks.
Every URL must be validated before crawling, including redirect destinations.
"""
import ipaddress
import socket
from urllib.parse import urlparse


BLOCKED_NETWORKS = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),  # link-local / AWS metadata
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),   # shared address space
    ipaddress.ip_network("198.18.0.0/15"),   # benchmarking
    ipaddress.ip_network("198.51.100.0/24"), # TEST-NET-2
    ipaddress.ip_network("203.0.113.0/24"),  # TEST-NET-3
    ipaddress.ip_network("240.0.0.0/4"),     # reserved
    ipaddress.ip_network("::1/128"),         # IPv6 loopback
    ipaddress.ip_network("fc00::/7"),        # IPv6 unique local
    ipaddress.ip_network("fe80::/10"),       # IPv6 link-local
]

LOOPBACK_HOSTNAMES = frozenset(["localhost", "127.0.0.1", "::1", "0.0.0.0"])

ALLOWED_SCHEMES = frozenset(["http", "https"])

# Max URL length to prevent DoS
MAX_URL_LENGTH = 2048


def validate_url_for_crawl(url: str) -> tuple[bool, str]:
    """
    Validates a URL before crawling. Returns (is_safe, reason).

    Rejects:
    - Non-http(s) schemes (file://, ftp://, etc.)
    - Loopback / localhost addresses
    - Private / reserved IP networks (SSRF protection)
    - Hostnames that resolve to private IPs
    - Malformed or unresolvable hostnames
    - Overly long URLs

    Must be called on EVERY URL before fetching, including redirect destinations.
    """
    if not url or not isinstance(url, str):
        return False, "URL is empty or not a string"

    if len(url) > MAX_URL_LENGTH:
        return False, f"URL exceeds maximum length of {MAX_URL_LENGTH} characters"

    parsed = urlparse(url)

    if parsed.scheme not in ALLOWED_SCHEMES:
        return False, f"Scheme {parsed.scheme!r} not allowed; only http and https are permitted"

    hostname = parsed.hostname
    if not hostname:
        return False, "No hostname in URL"

    # Reject known loopback names before DNS resolution
    if hostname.lower() in LOOPBACK_HOSTNAMES:
        return False, f"Loopback/localhost address {hostname!r} not allowed"

    # Resolve hostname and check against blocked networks
    try:
        # getaddrinfo returns all addresses (supports IPv6)
        addr_infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as e:
        return False, f"Could not resolve hostname {hostname!r}: {e}"

    for addr_info in addr_infos:
        raw_ip = addr_info[4][0]
        try:
            ip = ipaddress.ip_address(raw_ip)
        except ValueError:
            return False, f"Invalid IP address: {raw_ip!r}"

        if ip.is_loopback:
            return False, f"Loopback IP {ip} not allowed"

        if ip.is_link_local:
            return False, f"Link-local IP {ip} not allowed"

        for network in BLOCKED_NETWORKS:
            if ip.version == network.version and ip in network:
                return False, f"Private/reserved IP {ip} (network {network}) not allowed"

    return True, "ok"
