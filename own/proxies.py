"""Own proxy handling (anythingpaid/Afnan).

Replaces the original's third-party proxy lists with a local,
user-supplied proxies.txt. No remote list is fetched by default;
an optional URL can be set in config (proxies_url) and is fetched
only when the user asks for it.

Format of proxies.txt: one proxy per line, e.g.
    http://user:pass@127.0.0.1:8080
    socks5://127.0.0.1:1080
Lines starting with # are comments. Empty file = direct connection.
"""
from __future__ import annotations

import os
import random

import requests

DEFAULT_HEADERS = {
    "Accept": ("text/html,application/xhtml+xml,application/xml;q=0.9,"
               "image/webp,*/*;q=0.8"),
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}


def _default_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "proxies.txt")


def load_proxies(path: str | None = None) -> list[str]:
    """Load proxies from a file. Missing/empty file -> []."""
    path = path or _default_path()
    proxies = []
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    proxies.append(line)
    except OSError:
        return []
    return proxies


def get_random_proxy(proxies: list[str] | None = None,
                     rng: random.Random | None = None) -> str | None:
    proxies = proxies if proxies is not None else load_proxies()
    if not proxies:
        return None
    return (rng or random).choice(proxies)


def get_global_network_headers(country: str = "PK") -> dict:
    """Base headers for outgoing requests (UA is added by callers)."""
    from ua import generate_facebook_user_agent
    headers = dict(DEFAULT_HEADERS)
    headers["User-Agent"] = generate_facebook_user_agent(country)
    return headers


def fetch_proxy_list(url: str, timeout: int = 20) -> list[str]:
    """Fetch a user-configured proxy list URL. Only called on demand."""
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    return [ln.strip() for ln in resp.text.splitlines()
            if ln.strip() and not ln.strip().startswith("#")]


def session_with_proxy(proxy: str | None = None) -> requests.Session:
    session = requests.Session()
    if proxy:
        session.proxies = {"http": proxy, "https": proxy}
    return session
