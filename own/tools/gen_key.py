#!/usr/bin/env python3
"""Admin key generator for Afnan (anythingpaid) — ADMIN ONLY.

Mirrors Mediora's gen-license-key.js: offline Ed25519 signing, manual
sales, device-bound keys.

Usage:
  python3 tools/gen_key.py --init
      Generate a NEW keypair. Private key goes to
      ~/workspace/afnan-licence-private.pem (OUTSIDE the repo, 0600).
      Prints the PUBLIC key to paste into licence.py PUBLIC_KEY_B64.
      NEVER commit the private key, NEVER paste it in chat/email.

  python3 tools/gen_key.py --plan pro --device <device-id> --days 365
      Sign a licence key for a buyer. --device any = unbound key.
      The buyer gives you their Device ID from the Afnan menu
      (menu option: Show Device ID). Send ONLY the printed key.

  python3 tools/gen_key.py --verify AFNAN1-....
      Decode + verify a key (plan / device / expiry).

Private key location (in order): $AFNAN_LICENCE_PRIVATE_KEY,
~/workspace/afnan-licence-private.pem, ./afnan-licence-private.pem
(the last one is gitignored as a safety net — do NOT rely on it).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from licence import PLANS, device_id  # noqa: E402


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64u_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def private_key_path() -> str:
    env = os.environ.get("AFNAN_LICENCE_PRIVATE_KEY")
    if env:
        return env
    candidates = [
        os.path.expanduser("~/workspace/afnan-licence-private.pem"),
        os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "afnan-licence-private.pem"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return candidates[0]


def load_private_key():
    from cryptography.hazmat.primitives import serialization
    path = private_key_path()
    with open(path, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=None)


def cmd_init() -> int:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
    )
    from cryptography.hazmat.primitives import serialization
    path = private_key_path()
    if os.path.exists(path):
        print(f"Private key already exists at {path}")
        print("Refusing to overwrite. Delete it yourself if you really "
              "want a new pair (old keys will stop working).")
        return 1
    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(serialization.Encoding.PEM,
                            serialization.PrivateFormat.PKCS8,
                            serialization.NoEncryption())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(pem)
    os.chmod(path, 0o600)
    pub = key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    print(f"Private key saved (0600, OUTSIDE repo): {path}")
    print("NEVER commit it, NEVER paste it anywhere.")
    print()
    print("Paste this PUBLIC key into licence.py PUBLIC_KEY_B64:")
    print(base64.b64encode(pub).decode())
    return 0


def cmd_sign(plan: str, device: str, days: int) -> int:
    if plan not in PLANS:
        print(f"Unknown plan: {plan} (choose: {', '.join(PLANS)})")
        return 1
    if not (1 <= days <= 3650):
        print("--days must be 1..3650")
        return 1
    key = load_private_key()
    now = int(time.time())
    payload = {"device": device, "plan": plan,
               "exp": now + days * 86400, "issued": now}
    payload_bytes = json.dumps(payload, separators=(",", ":"),
                               sort_keys=True).encode()
    signature = key.sign(payload_bytes)
    licence_key = ("AFNAN1-" + _b64u_encode(payload_bytes) + "." +
                   _b64u_encode(signature))
    print(f"Plan:    {plan} ({PLANS[plan]['name']})")
    print(f"Device:  {device}")
    print(f"Days:    {days}  (expires {time.strftime('%Y-%m-%d', time.gmtime(payload['exp']))})")
    print()
    print("Send ONLY this key to the buyer:")
    print(licence_key)
    return 0


def cmd_verify(key_text: str) -> int:
    sys.path.insert(0, os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))))
    from licence import parse_key
    try:
        data = parse_key(key_text)
    except ValueError as exc:
        print(f"INVALID: {exc}")
        return 1
    print("VALID")
    print(f"  plan:    {data['plan']}")
    print(f"  device:  {data.get('device')}")
    print(f"  expires: {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(data['exp']))}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Afnan licence key admin tool")
    parser.add_argument("--init", action="store_true",
                        help="generate a new keypair")
    parser.add_argument("--plan", choices=list(PLANS),
                        help="plan for the new key")
    parser.add_argument("--device", default="",
                        help="buyer device id, or 'any'")
    parser.add_argument("--days", type=int, default=365,
                        help="validity in days (1..3650)")
    parser.add_argument("--verify", metavar="KEY",
                        help="verify a licence key")
    parser.add_argument("--my-device", action="store_true",
                        help="print this machine's device id")
    args = parser.parse_args()
    if args.my_device:
        print(device_id())
        return 0
    if args.init:
        return cmd_init()
    if args.verify:
        return cmd_verify(args.verify)
    if args.plan:
        return cmd_sign(args.plan, args.device or "any", args.days)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
