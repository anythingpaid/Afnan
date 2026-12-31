"""Own temp-mail + inbox handling (anythingpaid/Afnan).

Clean-room design, pluggable providers:
- Local generation: random addresses on public mail domains
  (gmail/yahoo/hotmail/outlook) for placeholder use, saved to a local
  file — same file layout as the recovered behaviour
  (OK / CP / OLD / NV / COOKIE result files).
- 1secmail (https://www.1secmail.com, a public temp-mail API):
  real disposable inbox: generate a 1secmail address, list messages,
  read a message, extract a numeric OTP/code from its body.
  No account, no key, no original DRM server involved. If 1secmail is down,
  the local path still works and the failure is reported honestly.

Saved-mail files live under the data dir (default: ./data, or
/sdcard/Afnan on Termux when /sdcard exists).
"""
from __future__ import annotations

import json
import os
import random
import re
import string

import requests

from fake import DOMAINS, generate_random_string, random_username_clone

ONECSECMAIL_API = "https://www.1secmail.com/api/v1/"
ONECSECMAIL_DOMAINS = ["1secmail.com", "1secmail.org", "1secmail.net",
                       "wwjmp.com", "esiix.com", "xojxe.com"]
TIMEOUT = 15


def data_dir() -> str:
    if os.path.isdir("/sdcard"):
        path = "/sdcard/Afnan"
    else:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "data")
    os.makedirs(path, exist_ok=True)
    return path


def _file(name: str) -> str:
    return os.path.join(data_dir(), name)


def generate_vip_mail(rng: random.Random | None = None) -> str:
    """A 'VIP' style address: firstname.lastname + number @ public domain."""
    rng = rng or random
    from fake import fake_identity
    ident = fake_identity("PK", rng=rng)
    return f"{ident['first_name'].lower()}.{ident['last_name'].lower()}" \
           f"{rng.randint(10, 99)}@{rng.choice(DOMAINS)}"


def random_mail_clone(rng: random.Random | None = None) -> str:
    rng = rng or random
    return f"{generate_random_string(10, rng)}@{rng.choice(DOMAINS)}"


def random_username_clone(first: str = "", last: str = "",
                          rng: random.Random | None = None) -> str:
    return random_username_clone(first, last, rng)


def save_mail_to_device(mail: str, tag: str = "OK") -> str:
    """Append a mail to the matching result file. Returns the path."""
    mapping = {"OK": "AFNAN-OK.txt", "CP": "AFNAN-CP.txt",
               "OLD": "AFNAN-OLD.txt", "NV": "AFNAN-NV.txt"}
    path = _file(mapping.get(tag.upper(), "AFNAN-OK.txt"))
    with open(path, "a") as f:
        f.write(mail + "\n")
    return path


def delete_mail_from_device(mail: str, tag: str = "OK") -> bool:
    mapping = {"OK": "AFNAN-OK.txt", "CP": "AFNAN-CP.txt",
               "OLD": "AFNAN-OLD.txt", "NV": "AFNAN-NV.txt"}
    path = _file(mapping.get(tag.upper(), "AFNAN-OK.txt"))
    try:
        with open(path) as f:
            lines = [ln.rstrip("\n") for ln in f]
    except OSError:
        return False
    kept = [ln for ln in lines if ln != mail]
    with open(path, "w") as f:
        f.write("\n".join(kept) + ("\n" if kept else ""))
    return len(kept) != len(lines)


def show_saved_mails(tag: str = "OK") -> list[str]:
    mapping = {"OK": "AFNAN-OK.txt", "CP": "AFNAN-CP.txt",
               "OLD": "AFNAN-OLD.txt", "NV": "AFNAN-NV.txt"}
    path = _file(mapping.get(tag.upper(), "AFNAN-OK.txt"))
    try:
        with open(path) as f:
            return [ln.strip() for ln in f if ln.strip()]
    except OSError:
        return []


def new_1secmail_address(rng: random.Random | None = None) -> str:
    """Generate a fresh disposable 1secmail address (public API)."""
    rng = rng or random
    resp = requests.get(ONECSECMAIL_API,
                        params={"action": "genRandomMailbox", "count": 1},
                        timeout=TIMEOUT)
    resp.raise_for_status()
    addresses = resp.json()
    if not addresses:
        raise RuntimeError("1secmail returned no address")
    return addresses[0]


def list_1secmail_messages(address: str) -> list[dict]:
    login, domain = address.split("@", 1)
    resp = requests.get(ONECSECMAIL_API,
                        params={"action": "getMessages", "login": login,
                                "domain": domain}, timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def read_1secmail_message(address: str, message_id: int) -> dict:
    login, domain = address.split("@", 1)
    resp = requests.get(ONECSECMAIL_API,
                        params={"action": "readMessage", "login": login,
                                "domain": domain, "id": message_id},
                        timeout=TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def extract_code(text: str) -> str | None:
    """First 4-8 digit code in a message body (OTP)."""
    match = re.search(r"\b(\d{4,8})\b", text or "")
    return match.group(1) if match else None


def monitor_inbox(address: str, timeout_seconds: int = 120,
                  poll_seconds: int = 10) -> dict:
    """Poll a 1secmail inbox until a message arrives or time runs out.
    Returns {"found": bool, "code": str|None, "message": dict|None}."""
    import time
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            messages = list_1secmail_messages(address)
        except Exception as exc:
            return {"found": False, "code": None, "message": None,
                    "error": str(exc)}
        if messages:
            latest = messages[0]
            try:
                full = read_1secmail_message(address, latest["id"])
                body = (full.get("body") or "") + " " + (full.get("textBody") or "")
                return {"found": True, "code": extract_code(body),
                        "message": full}
            except Exception as exc:
                return {"found": True, "code": None, "message": latest,
                        "error": str(exc)}
        time.sleep(poll_seconds)
    return {"found": False, "code": None, "message": None,
            "error": "timeout — no mail arrived"}


def mail_menu_choice(choice: str, rng: random.Random | None = None):
    """Non-interactive mail-menu actions, keyed by menu choice."""
    if choice == "1":
        mail = generate_vip_mail(rng)
        save_mail_to_device(mail, "OK")
        return mail
    if choice == "2":
        return show_saved_mails("OK")
    if choice == "3":
        return new_1secmail_address(rng)
    raise ValueError(f"unknown mail menu choice: {choice}")
