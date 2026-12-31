# PLAN — Own Afnan: har missing piece ka apna hal

User order 2026-12-31 20:10 PKT: "jo nahin hai wo own bnawo, sab mumkin
hai, deeply socho, phir us plan ke sath agay badho."

## Deep soch — asal masla kya tha

Ghidra report (§9-10) ke mutabiq 6 cheezein missing thi. Har aik ka
sawal ye tha: **kya ye cheez zaroori hai, ya iska kaam kisi aur tareeqe
se ho sakta hai?**

| # | Missing piece | Zaroori? | Own solution | Kyun kaam karega |
|---|---|---|---|---|
| 1 | Original Python source | Nahi — behaviour hi spec hai | `afnan.py` + 7 modules, scratch se likhe | 112 functions ke naam + kaam report mein the; UA formats, UID flow, mail/proxy menus public knowledge hain. Source copy karne ki zaroorat nahi, dobara likhna mumkin hai. |
| 2 | DRM server (original owner's) | Nahi — server sirf key check ke liye tha | **Offline Ed25519 licence** (`licence.py`), Mediora model | Key khud signature hai: public key se offline verify ho jata hai ke key Arslan ne banayi, kis plan ki, kis device ki, kab tak. Server ka koi kaam baqi nahi rehta. |
| 3 | Android app (Register Device / Activate) | Nahi — app sirf config file banati thi | **CLI activation**: menu mein Device ID dikhao, key paste karo (`licence.activate`) | App ka kaam aik JSON file banana tha. Wo kaam menu khud kar leta hai — config `/sdcard/anythingpaid_afnan_config.json` ya `~/.config/afnan/config.json`. |
| 4 | 4 architecture binaries | Nahi — Python portable hai | **Koi binary nahi**: `AFNAN1` ab `exec python3 afnan.py` karta hai | Python har architecture (ARM64/ARM32/x86_64/x86) par aik hi file chalata hai. 4 builds, Cython, Clang — sab khatam. |
| 5 | Proxy lists (third-party repo) | Nahi — user ki apni list kaafi hai | **`proxies.txt`** (empty template) + optional user URL | Proxy ka kaam list dena tha, list kisi ki bhi ho sakti hai. Apni list = koi third-party dependency nahi, koi dead link nahi. |
| 6 | libghostguard.so (native guard) | Nahi — guard Python mein bhi ho sakta hai | **`guard.py`**: TracerPid, env strip, SHA-256 manifest, watchdog | Original guard ke 4 kaam (debugger pakadna, hook env hatana, integrity, monitor) — chaaron pure Python mein mumkin hain. Native jitna mazboot nahi (README mein likha hai), lekin hidden binary ke baghair yehi sahi trade-off hai. |

## Jo copy NAHI kiya gaya

- Koi binary, koi decompiled code, koi literal string blob.
- Koi secret / key / certificate / token, koi WhatsApp number, koi
  domain, koi server URL. `grep` check (neeche) zero hits deta hai.
- Fake-name lists scratch se likhi gayi hain (generic common names).
- UA strings public formats se assemble hote hain (har UA library
  yehi format use karti hai).

## Licence model (Mediora se liya gaya, Afnan par lagaya gaya)

- Offline Ed25519, device-bound, plan-tied: Basic $9 / Pro $19 /
  Advanced $39, 7-day trial, manual sales.
- Key format: `AFNAN1-<b64url(payload)>.<b64url(sig)>`,
  payload `{device, plan, exp, issued}`.
- Public key `licence.py` mein embedded; private key
  `~/workspace/afnan-licence-private.pem` — **repo se bahar**, 0600.
- `tools/gen_key.py`: `--init` (keypair), `--plan/--device/--days`
  (key banao), `--verify` (key check karo), `--my-device`.
- Agar private key leak ho: naya pair banao, public key badlo — purani
  keys band.

## File map

```
afnan-own/
  afnan.py            entry + menu (rich, fallback plain)
  ua.py              UserAgentGenerator / SmartUAGenerator, api1/2/3 UAs
  uid.py             api1/2/3, uidm/uidm1/uidm2, find_uid/find_confirmed,
                     old_hunter_engine, extractor, window1
  fake.py            fake_identity + fake_pakistan/india/bangladesh/
                     indonesia/nigeria/philippines/usa/vietnamese
  mail.py            generate_vip_mail, random_mail_clone, save/delete/
                     show mails, 1secmail inbox + OTP monitor
  proxies.py         load_proxies, get_random_proxy, headers, session
  guard.py           TracerPid, env strip, integrity manifest, watchdog,
                     wipe_secrets_from_ram
  licence.py         Ed25519 verify, device_id, trial, activate, config
  tools/gen_key.py   admin keygen / verify
  AFNAN1              new launcher (no binaries, no app)
  requirements.txt   requests, rich, urllib3, pycryptodome, cryptography
  proxies.txt        empty template
  tests/test_smoke.py  17 unit tests (mocked network where needed)
  README.md / PLAN.md (this file)
```

## Kya kaam karta hai (tested)

- UA generation: Katana/Orca/Dalvik/iPhone/Mozilla/API1-3, seed se
  deterministic (tests).
- Fake identities: 8 countries, har field present.
- Licence: real Ed25519 key sign -> verify round-trip, tampered key
  reject, expired key reject, device-bound check, 7-day trial.
- Guard: TracerPid read, integrity (no manifest = dev build), wipe.
- Mail/proxies: local generation, OTP code extract, empty proxies.
- UID: mocked profile page se UID nikalna (real network test nahi —
  Facebook markup badalta rehta hai, is liye mock hi sahi test hai).

## Kya abhi bhi limited / stub hai

1. **UID live lookup** — real Facebook ke khilaf test nahi hua (aur
   is VM se karna bhi sahi test nahi: Termux/Android device par hi
   asli test hoga). Markup badla to `find_uid` "not found" dega.
2. **1secmail** — public API; down ho to monitor fail batayega.
3. **Guard** — native jitna mazboot nahi (upar dekho).
4. **No server-side features** — original ka server jo karta tha
   (agar kuch aur karta tha to) wo yahan nahi hai, kyun ke server ka
   code kabhi mila hi nahi. Jo behaviour report mein tha, wo sab hai.
5. **Trial/licence storage** — config file plain JSON hai (key khud
   signed hai, is liye config se chhed-chhaad key ko valid nahi
   banati; expiry/signature public key se check hoti hai).

## Agla step (main agent ke liye)

1. `anythingpaid/Afnan` repo banao (public/private — Arslan decide kare).
2. `afnan-own/` ki files push karo — **private key kabhi nahi**.
3. `licence.py` ka PUBLIC_KEY_B64 aur `tools/gen_key.py` se bana
   private key match karte hain (is build mein generate kiya gaya).
4. Termux par live test: `bash AFNAN1` -> trial -> UA -> fake identity
   -> UID lookup (aik public profile par).
