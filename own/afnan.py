#!/usr/bin/env python3
"""Afnan (anythingpaid) — own clean-room Termux tool.

Entry point + menu. No server, no Android app, no binaries.
Licence: offline Ed25519 key or 7-day trial (see licence.py).

Usage:
  python3 afnan.py                 interactive menu
  python3 afnan.py --help          this help
  python3 afnan.py --version       version
  python3 afnan.py --smoke-test    offline self-test (no network)
  python3 afnan.py --device-id     print this device's id (for activation)
"""
from __future__ import annotations

import argparse
import os
import sys
import time

VERSION = "1.0.0"
APP_NAME = "AFNAN"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import guard  # noqa: E402
import licence  # noqa: E402
from fake import COUNTRIES, fake_identity  # noqa: E402
from mail import (generate_vip_mail, monitor_inbox, new_1secmail_address,  # noqa: E402
                  random_mail_clone, save_mail_to_device, show_saved_mails)
from proxies import get_random_proxy, load_proxies  # noqa: E402
from ua import SmartUAGenerator, UserAgentGenerator  # noqa: E402
from uid import find_confirmed, find_uid  # noqa: E402

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    _RICH = True
except Exception:
    _RICH = False


def _print(text: str) -> None:
    print(text)


def banner() -> None:
    logo = (
        "==========================================\n"
        "         AFNAN COMMAND LAUNCHER\n"
        "         Owner: @anythingpaid\n"
        f"         Version: {VERSION} (own build)\n"
        "=========================================="
    )
    if _RICH:
        Console().print(Panel(logo, style="cyan"))
    else:
        _print(logo)


def clear() -> None:
    os.system("clear" if os.name == "posix" else "cls")


def pause() -> None:
    input("\n[Enter] dabao wapas jane ke liye... ")


def licence_gate() -> dict:
    """Return licence status; trial / licensed may proceed, locked may not."""
    status = licence.licence_status()
    if status["state"] == "licensed":
        _print(f"[+] Licensed: {status['plan']} "
               f"(expires {time.strftime('%Y-%m-%d', time.gmtime(status['expires']))})")
    elif status["state"] == "trial":
        _print(f"[*] Trial: {status['days_left']:.1f} din baqi hain "
               f"({licence.TRIAL_DAYS} din ki trial).")
    elif status["state"] == "invalid_key":
        _print(f"[!] Key ghalat hai: {status.get('error')}")
    else:
        _print("[!] Trial khatam. Activate karo — menu mein option 9.")
    return status


def menu_ua() -> None:
    _print("\n--- User-Agent Generator ---")
    country = input("Country code [PK]: ").strip().upper() or "PK"
    gen = SmartUAGenerator(country)
    for label, fn in (("Katana (FB app)", gen.generate_facebook_katana_user_agent),
                      ("Orca (Messenger)", gen.generate_facebook_orca_user_agent),
                      ("Dalvik", gen.generate_dalvik_user_agent),
                      ("iPhone", gen.generate_iphone_user_agent),
                      ("Mozilla", gen.generate_mozilla_user_agent),
                      ("API1", gen.generate_api1_ua),
                      ("API2", gen.generate_api2_ua),
                      ("API3", gen.generate_api3_ua)):
        _print(f"\n{label}:\n  {fn()}")


def menu_uid() -> None:
    _print("\n--- UID Finder (public lookup, no login) ---")
    ident = input("Username, profile URL ya numeric ID: ").strip()
    if not ident:
        return
    ident = ident.rstrip("/").split("/")[-1].split("?")[0]
    _print("[*] Dhoond raha hoon (api1 -> api2 -> api3)...")
    from uid import old_hunter_engine
    result = old_hunter_engine(ident)
    if result.get("found"):
        _print(f"[+] UID mil gaya: {result['uid']} (via {result.get('method')})")
        confirmed = find_confirmed(ident)
        _print(f"    Confirm: {confirmed.get('confirmed')}")
    else:
        _print(f"[-] Nahi mila: {result.get('detail')}")
        _print("    (Facebook ka public page badal gaya ho to ye fail ho "
               "sakta hai — koi fake UID nahi diya jata.)")


def menu_fake() -> None:
    _print("\n--- Fake Identity ---")
    _print("Countries: " + ", ".join(COUNTRIES))
    country = input("Country [PK]: ").strip().upper() or "PK"
    ident = fake_identity(country)
    for key, value in ident.items():
        _print(f"  {key}: {value}")
    _print("  (Ye nakli identity hai — kisi asli shakhs ki nahi.)")


def menu_mail() -> None:
    while True:
        _print("\n--- Mail Menu ---")
        _print("  1. Generate VIP mail (local, save ho jayega)")
        _print("  2. Random mail")
        _print("  3. Show saved mails")
        _print("  4. New temp inbox (1secmail, real inbox)")
        _print("  5. Monitor inbox for OTP code")
        _print("  0. Wapas")
        choice = input("  Choice: ").strip()
        if choice == "0":
            return
        if choice == "1":
            mail = generate_vip_mail()
            save_mail_to_device(mail, "OK")
            _print(f"[+] {mail}  (saved to AFNAN-OK.txt)")
        elif choice == "2":
            _print(f"[+] {random_mail_clone()}")
        elif choice == "3":
            mails = show_saved_mails("OK")
            _print("\n".join(mails) if mails else "  (koi saved mail nahi)")
        elif choice == "4":
            try:
                _print(f"[+] Temp inbox: {new_1secmail_address()}")
            except Exception as exc:
                _print(f"[!] 1secmail fail: {exc}")
        elif choice == "5":
            address = input("  Temp address: ").strip()
            _print("[*] Inbox check ho raha hai (120s tak)...")
            result = monitor_inbox(address, timeout_seconds=120)
            if result.get("found"):
                _print(f"[+] Mail aaya! Code: {result.get('code')}")
            else:
                _print(f"[-] {result.get('error')}")
        else:
            _print("Ghalat choice.")


def menu_proxies() -> None:
    proxies = load_proxies()
    _print(f"\n--- Proxies: {len(proxies)} loaded (proxies.txt) ---")
    if proxies:
        _print(f"  Random: {get_random_proxy(proxies)}")
    else:
        _print("  (proxies.txt khaali hai — direct connection.)")
        _print("  Apni proxies proxies.txt mein daalo, aik per line.")


def menu_activate() -> None:
    _print("\n--- Activate ---")
    _print(f"Device ID: {licence.device_id()}")
    _print("Ye Device ID seller ko do, key lo, phir yahan paste karo.")
    key = input("Licence key paste karo (khali = wapas): ").strip()
    if not key:
        return
    try:
        data = licence.activate(key)
        _print(f"[+] Activated! Plan: {data['plan']}, "
               f"expiry: {time.strftime('%Y-%m-%d', time.gmtime(data['exp']))}")
    except ValueError as exc:
        _print(f"[!] Activate fail: {exc}")


def main_menu() -> None:
    guard.check_startup()
    watchdog = guard.start_watchdog()
    try:
        while True:
            clear()
            banner()
            status = licence_gate()
            _print("\n  1. User-Agent Generator")
            _print("  2. UID Finder")
            _print("  3. Fake Identity")
            _print("  4. Mail Menu")
            _print("  5. Proxies")
            _print("  6. Show Device ID")
            _print("  7. Licence status")
            _print("  8. Activate (key paste karo)")
            _print("  0. Exit")
            if status["state"] == "locked":
                _print("\n  [!] Trial khatam — sirf 6, 7, 8 khule hain.")
            choice = input("\n  Choice: ").strip()
            if choice == "0":
                _print("Allah Hafiz.")
                return
            if status["state"] == "locked" and choice not in ("6", "7", "8"):
                _print("[!] Pehle activate karo (option 8).")
                pause()
                continue
            if choice == "1":
                menu_ua()
            elif choice == "2":
                menu_uid()
            elif choice == "3":
                menu_fake()
            elif choice == "4":
                menu_mail()
            elif choice == "5":
                menu_proxies()
            elif choice == "6":
                _print(f"\nDevice ID: {licence.device_id()}")
            elif choice == "7":
                _print(f"\n{licence.licence_status()}")
            elif choice == "8":
                menu_activate()
            else:
                _print("Ghalat choice.")
            pause()
    finally:
        watchdog.stop()


def smoke_test() -> int:
    """Offline self-test: UA, fake identity, licence, guard. No network."""
    import random
    rng = random.Random(42)
    gen = UserAgentGenerator("PK", seed=42)
    ua = gen.generate_facebook_katana_user_agent()
    assert "com.facebook.katana" in ua and "FBAV/" in ua, ua
    assert "Dalvik" in gen.generate_dalvik_user_agent()
    assert "iPhone" in gen.generate_iphone_user_agent()
    ident = fake_identity("PK", rng=rng)
    assert ident["country"] == "PK" and "@" in ident["email"], ident
    assert fake_identity("VN", rng=rng)["country"] == "VN"
    assert len(licence.device_id()) == 32
    assert licence.trial_status({"first_seen": time.time()})["active"]
    assert guard.tracer_pid() in (-1, 0) or guard.tracer_pid() >= 0
    assert load_proxies() == []
    _print(f"SMOKE OK: UA, fake identity, licence, guard, proxies")
    _print(f"  sample UA: {ua[:120]}...")
    _print(f"  sample identity: {ident['name']} <{ident['email']}>")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="afnan", description="Afnan (anythingpaid) — own clean-room tool")
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--device-id", action="store_true")
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args(argv)
    if args.version:
        print(f"Afnan {VERSION} (anythingpaid, own build)")
        return 0
    if args.device_id:
        print(licence.device_id())
        return 0
    if args.smoke_test:
        return smoke_test()
    main_menu()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
