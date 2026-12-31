"""Own offline licence for Afnan (anythingpaid).

Model reused from Mediora: offline Ed25519-signed keys, device-bound,
plan-tied, 7-day trial, manual key sales. No server, no network call.

Key format:  AFNAN1-<base64url(payload)>.<base64url(signature)>
payload (JSON): {"device": "<device id or 'any'>", "plan": "basic|pro|advanced",
                 "exp": <unix expiry>, "issued": <unix issued>}
Signature: Ed25519 over the raw payload bytes.

Only the PUBLIC key lives here. The private key is held by the admin only
(see tools/gen_key.py) and must NEVER be committed to the repo.
Public key below was generated 2026-12-31 for anythingpaid/Afnan.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
import time
import uuid

PUBLIC_KEY_B64 = "WyIpun+Ry1r3Oy8vzJ+enkDZXZ8ZiNGVDf/kyfPFNYk="

PLANS = {
    "basic": {"name": "Basic", "price_usd": 9, "max_profiles": 3, "ai": False},
    "pro": {"name": "Pro", "price_usd": 19, "max_profiles": 10, "ai": False},
    "advanced": {"name": "Advanced", "price_usd": 39, "max_profiles": 100, "ai": True},
}
TRIAL_DAYS = 7
KEY_PREFIX = "AFNAN1-"


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64u_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def device_id() -> str:
    """Stable device fingerprint: machine-id if present, else host+MAC hash.

    Same idea as Mediora's machine id shown on the activation screen.
    The raw MAC / hostname are never sent anywhere; only this hash is used.
    """
    raw = ""
    for path in ("/etc/machine-id", "/var/lib/dbus/machine-id",
                 "/data/data/com.termux/files/usr/var/lib/dbus/machine-id"):
        try:
            with open(path) as f:
                raw = f.read().strip()
                if raw:
                    break
        except OSError:
            continue
    if not raw:
        node = uuid.getnode()
        raw = f"{platform.node()}|{platform.machine()}|{node:x}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def _verify_signature(payload: bytes, signature: bytes) -> bool:
    pub_raw = base64.b64decode(PUBLIC_KEY_B64)
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PublicKey,
        )
        Ed25519PublicKey.from_public_bytes(pub_raw).verify(signature, payload)
        return True
    except Exception:
        pass
    try:
        from Crypto.PublicKey import ECC
        from Crypto.Signature import eddsa
        key = ECC.import_key(pub_raw, curve_name="Ed25519")
        verifier = eddsa.new(key, "rfc8032")
        verifier.verify(payload, signature)
        return True
    except Exception:
        return False


def parse_key(key: str) -> dict:
    """Parse + verify a licence key. Raises ValueError with a plain reason."""
    key = (key or "").strip()
    if not key.startswith(KEY_PREFIX):
        raise ValueError("key must start with AFNAN1-")
    body = key[len(KEY_PREFIX):]
    try:
        payload_b64, sig_b64 = body.split(".", 1)
        payload = _b64u_decode(payload_b64)
        signature = _b64u_decode(sig_b64)
    except Exception:
        raise ValueError("malformed key")
    if not _verify_signature(payload, signature):
        raise ValueError("bad signature — key was not issued by anythingpaid")
    try:
        data = json.loads(payload.decode())
    except Exception:
        raise ValueError("malformed key payload")
    if data.get("plan") not in PLANS:
        raise ValueError("unknown plan in key")
    if not isinstance(data.get("exp"), (int, float)):
        raise ValueError("key has no expiry")
    if data["exp"] <= time.time():
        raise ValueError("key expired")
    device = data.get("device", "")
    if device not in ("any", "", None) and device != device_id():
        raise ValueError("key is bound to a different device")
    return data


def config_paths():
    """Config locations: Termux/sdcard first, then ~/.config/afnan/."""
    paths = []
    sdcard = "/sdcard/anythingpaid_afnan_config.json"
    paths.append(sdcard)
    home = os.path.expanduser("~/.config/afnan/config.json")
    paths.append(home)
    return paths


def load_config() -> dict:
    for path in config_paths():
        try:
            with open(path) as f:
                return json.load(f)
        except (OSError, ValueError):
            continue
    return {}


def save_config(data: dict) -> str:
    """Save config to the first writable location. Returns the path used."""
    last_error = None
    for path in config_paths():
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                json.dump(data, f, indent=2)
            return path
        except OSError as exc:
            last_error = exc
    raise OSError(f"could not save config: {last_error}")


def trial_status(config: dict | None = None) -> dict:
    """7-day trial: starts on first run (first_seen in config)."""
    config = config if config is not None else load_config()
    now = time.time()
    first_seen = config.get("first_seen")
    if not first_seen:
        first_seen = now
        config["first_seen"] = first_seen
        try:
            save_config(config)
        except OSError:
            pass
    remaining = TRIAL_DAYS * 86400 - (now - first_seen)
    return {"active": remaining > 0, "days_left": max(0.0, remaining / 86400),
            "first_seen": first_seen}


def licence_status(config: dict | None = None) -> dict:
    """Overall status: valid key wins, else trial, else locked."""
    config = config if config is not None else load_config()
    key = config.get("licence_key", "")
    if key:
        try:
            data = parse_key(key)
            return {"state": "licensed", "plan": data["plan"],
                    "expires": data["exp"], "device": data.get("device")}
        except ValueError as exc:
            return {"state": "invalid_key", "error": str(exc)}
    trial = trial_status(config)
    if trial["active"]:
        return {"state": "trial", "days_left": trial["days_left"]}
    return {"state": "locked", "days_left": 0.0}


def activate(key: str) -> dict:
    """Verify a pasted key and save it. Returns the parsed key data."""
    data = parse_key(key)
    config = load_config()
    config["licence_key"] = key.strip()
    config["plan"] = data["plan"]
    config["activated_at"] = time.time()
    save_config(config)
    return data
