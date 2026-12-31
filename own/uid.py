"""Own Facebook UID finder (anythingpaid/Afnan).

Clean-room, honest scope: this finds the PUBLIC numeric UID for a
Facebook profile/username using only public endpoints, with no login,
no password, no token and no credentials of any kind.

Method (best effort, documented in README):
1. Numeric input -> treated as a candidate UID, validated by a public
   graph.facebook.com lookup (without a token Facebook normally returns
   an error; that error is reported, not hidden).
2. Username / profile URL -> the public profile page is fetched and the
   `"userID":"<digits>"` / `profile_id` marker in its public HTML is
   parsed. Facebook changes this markup often, so a failure returns a
   clear "not found / page changed" result instead of a fake UID.
3. api1/api2/api3 and uidm/uidm1/uidm2 are three lookup strategies
   (Katana UA, Dalvik UA, Mozilla UA) — same logic, different UA,
   because Facebook serves different markup per client.

Nothing here creates, recovers or logs into an account.
"""
from __future__ import annotations

import json
import re
import time

import requests

from ua import (generate_api1_ua, generate_api2_ua, generate_api3_ua,
                generate_facebook_user_agent)

GRAPH_URL = "https://graph.facebook.com/{identifier}"
PROFILE_URL = "https://www.facebook.com/{identifier}"
TIMEOUT = 15

_UID_RE = re.compile(r'"userID"\s*:\s*"(?P<uid>\d+)"')
_PROFILE_ID_RE = re.compile(r'"profile_id"\s*:\s*(?P<uid>\d+)')
_ENTITY_ID_RE = re.compile(r'"entity_id"\s*:\s*"(?P<uid>\d+)"')


def _extract_uid(html: str) -> str | None:
    for pattern in (_UID_RE, _PROFILE_ID_RE, _ENTITY_ID_RE):
        match = pattern.search(html or "")
        if match:
            return match.group("uid")
    return None


def _lookup(session: requests.Session, identifier: str, ua: str) -> dict:
    """One public lookup attempt. Returns a result dict, never raises
    for HTTP-level failures (those are reported in the dict)."""
    result = {"identifier": identifier, "uid": None, "found": False,
              "method": "public-page", "detail": ""}
    headers = {"User-Agent": ua, "Accept": "text/html,application/json"}
    # 1) numeric candidate: public graph lookup (no token)
    if identifier.isdigit():
        try:
            resp = session.get(GRAPH_URL.format(identifier=identifier),
                               headers=headers, timeout=TIMEOUT)
            try:
                data = resp.json()
            except ValueError:
                data = {}
            if isinstance(data, dict) and str(data.get("id")) == identifier:
                result.update(uid=identifier, found=True,
                              method="graph", detail="graph confirmed id")
                return result
            if isinstance(data, dict) and data.get("error"):
                result["detail"] = "graph: " + str(
                    data["error"].get("message", "access denied"))
            else:
                result["detail"] = f"graph: HTTP {resp.status_code}"
        except requests.RequestException as exc:
            result["detail"] = f"graph request failed: {exc}"
    # 2) public profile page
    try:
        resp = session.get(PROFILE_URL.format(identifier=identifier),
                           headers=headers, timeout=TIMEOUT,
                           allow_redirects=True)
        uid = _extract_uid(resp.text)
        if uid:
            result.update(uid=uid, found=True, method="public-page",
                          detail=f"found on profile page (HTTP {resp.status_code})")
        elif not result["detail"]:
            result["detail"] = (f"no UID marker on profile page "
                                f"(HTTP {resp.status_code})")
    except requests.RequestException as exc:
        if not result["detail"]:
            result["detail"] = f"profile request failed: {exc}"
    return result


def _make_session(proxy: str | None = None) -> requests.Session:
    session = requests.Session()
    if proxy:
        session.proxies = {"http": proxy, "https": proxy}
    return session


def find_uid(identifier: str, country: str = "PK",
             proxy: str | None = None) -> dict:
    return _lookup(_make_session(proxy), identifier.strip(),
                   generate_facebook_user_agent(country))


def find_confirmed(identifier: str, country: str = "PK",
                   proxy: str | None = None) -> dict:
    """find_uid, then a second attempt with a different UA to confirm."""
    first = find_uid(identifier, country, proxy)
    if first["found"]:
        second = _lookup(_make_session(proxy), identifier.strip(),
                         generate_api2_ua(country))
        first["confirmed"] = bool(second["found"] and
                                  second["uid"] == first["uid"])
        first["second_uid"] = second.get("uid")
    else:
        first["confirmed"] = False
    return first


def check_real_uid_silent(identifier: str, country: str = "PK") -> bool:
    try:
        return bool(find_uid(identifier, country)["found"])
    except Exception:
        return False


def print_target_info(result: dict) -> str:
    if result.get("found"):
        line = (f"UID: {result['uid']}  (via {result.get('method')})"
                + (f"  confirmed: {result.get('confirmed')}"
                   if "confirmed" in result else ""))
    else:
        line = (f"UID not found for '{result.get('identifier')}' — "
                f"{result.get('detail', 'unknown reason')}")
    print(line)
    return line


def extractor(text: str) -> list[str]:
    """Extract every numeric UID-looking token from arbitrary text."""
    return sorted(set(re.findall(r"\b\d{8,20}\b", text or "")))


def api1(identifier: str, country: str = "PK", proxy: str | None = None):
    return _lookup(_make_session(proxy), identifier, generate_api1_ua(country))


def api2(identifier: str, country: str = "PK", proxy: str | None = None):
    return _lookup(_make_session(proxy), identifier, generate_api2_ua(country))


def api3(identifier: str, country: str = "PK", proxy: str | None = None):
    return _lookup(_make_session(proxy), identifier, generate_api3_ua(country))


def uidm(identifier: str, country: str = "PK", proxy: str | None = None):
    return find_uid(identifier, country, proxy)


def uidm1(identifier: str, country: str = "PK", proxy: str | None = None):
    return api1(identifier, country, proxy)


def uidm2(identifier: str, country: str = "PK", proxy: str | None = None):
    return api2(identifier, country, proxy)


def old_hunter_engine(identifier: str, country: str = "PK"):
    """Legacy strategy: api1, then api2, then api3 — first hit wins."""
    for fn in (api1, api2, api3):
        result = fn(identifier, country)
        if result["found"]:
            result["engine"] = "old_hunter"
            return result
        time.sleep(1)
    result["engine"] = "old_hunter"
    return result


def old2_hunter_engine(identifier: str, country: str = "PK"):
    return old_hunter_engine(identifier, country)


def old1(identifier: str, country: str = "PK"):
    return api1(identifier, country)


def old2(identifier: str, country: str = "PK"):
    return api2(identifier, country)


def window1(results: list[dict]) -> str:
    """One-line summary window for a batch of lookup results."""
    found = [r for r in results if r.get("found")]
    lines = [f"checked: {len(results)}  found: {len(found)}"]
    for r in found:
        lines.append(f"  {r.get('identifier')} -> {r.get('uid')}")
    return "\n".join(lines)
