"""Smoke tests for own Afnan. Offline except mocked network tests."""
import json
import os
import sys
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fake
import guard
import licence
import mail
import proxies
import ua
import uid


class TestUA(unittest.TestCase):
    def test_katana(self):
        gen = ua.UserAgentGenerator("PK", seed=1)
        out = gen.generate_facebook_katana_user_agent()
        self.assertIn("com.facebook.katana", out)
        self.assertIn("FBAV/", out)
        self.assertIn("FBLC/", out)

    def test_all_variants(self):
        gen = ua.SmartUAGenerator("IN", seed=2)
        self.assertIn("Dalvik", gen.generate_api2_ua())
        self.assertIn("Mozilla", gen.generate_api3_ua())
        self.assertIn("iPhone", gen.generate_iphone_user_agent())
        self.assertIn("com.facebook.orca",
                      gen.generate_facebook_orca_user_agent())

    def test_deterministic_seed(self):
        a = ua.UserAgentGenerator("PK", seed=7).generate_user_agent()
        b = ua.UserAgentGenerator("PK", seed=7).generate_user_agent()
        self.assertEqual(a, b)


class TestFake(unittest.TestCase):
    def test_all_countries(self):
        for code in fake.COUNTRIES:
            ident = fake.fake_identity(code)
            self.assertEqual(ident["country"], code)
            self.assertIn("@", ident["email"])
            self.assertIn(ident["city"],
                          fake.COUNTRIES[code]["cities"])

    def test_username(self):
        self.assertTrue(fake.random_username_clone("Ali", "Khan")
                        .startswith("alikhan"))


class TestLicence(unittest.TestCase):
    def _sign(self, payload):
        """Sign with a fresh ephemeral keypair; point licence.py at its
        public key so the test is self-contained (no private key file)."""
        import base64
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PrivateKey,
        )
        from cryptography.hazmat.primitives import serialization
        key = Ed25519PrivateKey.generate()
        pub = key.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        licence.PUBLIC_KEY_B64 = base64.b64encode(pub).decode()
        raw = json.dumps(payload, separators=(",", ":"),
                         sort_keys=True).encode()
        sig = key.sign(raw)
        b64u = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
        return "AFNAN1-" + b64u(raw) + "." + b64u(sig)

    def test_roundtrip_valid_key(self):
        key = self._sign({"device": "any", "plan": "pro",
                          "exp": int(time.time()) + 86400,
                          "issued": int(time.time())})
        data = licence.parse_key(key)
        self.assertEqual(data["plan"], "pro")

    def test_tampered_key_rejected(self):
        key = self._sign({"device": "any", "plan": "pro",
                          "exp": int(time.time()) + 86400,
                          "issued": int(time.time())})
        bad = key[:-2] + ("AA" if key[-2:] != "AA" else "BB")
        with self.assertRaises(ValueError):
            licence.parse_key(bad)

    def test_expired_key_rejected(self):
        key = self._sign({"device": "any", "plan": "basic",
                          "exp": int(time.time()) - 10,
                          "issued": int(time.time()) - 90000})
        with self.assertRaises(ValueError):
            licence.parse_key(key)

    def test_trial(self):
        status = licence.trial_status({"first_seen": time.time()})
        self.assertTrue(status["active"])
        old = licence.trial_status(
            {"first_seen": time.time() - 8 * 86400})
        self.assertFalse(old["active"])

    def test_device_id_stable(self):
        self.assertEqual(licence.device_id(), licence.device_id())
        self.assertEqual(len(licence.device_id()), 32)


class TestGuard(unittest.TestCase):
    def test_tracer_pid_readable(self):
        self.assertIsInstance(guard.tracer_pid(), int)

    def test_integrity_no_manifest(self):
        ok, problems = guard.verify_integrity()
        self.assertTrue(ok)  # dev build: no manifest yet

    def test_wipe(self):
        buf = bytearray(b"secret123")
        guard.wipe_secrets_from_ram(buf)
        self.assertEqual(buf, bytearray())


class TestMailProxies(unittest.TestCase):
    def test_mail_local(self):
        self.assertIn("@", mail.generate_vip_mail())
        self.assertIn("@", mail.random_mail_clone())
        self.assertEqual(mail.extract_code("Your code is 482913"), "482913")
        self.assertIsNone(mail.extract_code("no code here"))

    def test_proxies_empty_template(self):
        self.assertEqual(proxies.load_proxies(), [])
        self.assertIsNone(proxies.get_random_proxy([]))

    def test_uid_extractor(self):
        self.assertEqual(uid.extractor("id 61594935119156 and 123"),
                         ["61594935119156"])


class TestUIDMocked(unittest.TestCase):
    def test_find_uid_mocked_page(self):
        fake_resp = mock.Mock()
        fake_resp.status_code = 200
        fake_resp.text = '{"userID":"61594935119156"}'
        fake_resp.json.side_effect = ValueError("not json")
        session = mock.Mock()
        session.get.return_value = fake_resp
        result = uid._lookup(session, "someone", "Mozilla/5.0")
        self.assertTrue(result["found"])
        self.assertEqual(result["uid"], "61594935119156")


if __name__ == "__main__":
    unittest.main(verbosity=2)
