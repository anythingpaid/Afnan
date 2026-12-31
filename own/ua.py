"""Own Facebook user-agent generation (anythingpaid/Afnan).

Clean-room: UA strings are assembled from the PUBLIC, well-known formats
used by the Facebook Android app (Katana), Messenger (Orca), Dalvik and
iPhone clients — the same formats any UA library publishes. No code or
literal strings were copied from the original binary; version numbers,
device models and locales are generated from tables written here.

Formats:
  Katana:  [FBAN/FB4A;FBAV/<ver>;FBBV/<build>;FBDM/{density=..;...};
            FBLC/<locale>;FBRV/<rev>;FBCR/<carrier>;FBMF/<brand>;
            FBBD/<brand>;FBPN/com.facebook.katana;FBDV/<model>;
            FBSV/<android>;FBOP/1;FBCA/arm64-v8a:;]
  Orca:    same shape with FBPN/com.facebook.orca
  Dalvik:  Dalvik/2.1.0 (Linux; U; Android <ver>; <model> Build/<build>)
  iPhone:  Mozilla/5.0 (iPhone; CPU iPhone OS <ios> like Mac OS X) ...
"""
from __future__ import annotations

import random

BRANDS = {
    "Samsung": ["SM-A146P", "SM-A145F", "SM-M146B", "SM-G991B", "SM-A336E",
                "SM-A325F", "SM-S911B", "SM-A736B"],
    "Xiaomi": ["Redmi Note 11", "Redmi Note 12", "Redmi 10", "Mi 11 Lite",
               "POCO X3 Pro", "Redmi Note 13 Pro"],
    "Oppo": ["CPH2387", "CPH2477", "CPH2525", "A57", "Reno8"],
    "Vivo": ["V2027", "V2111", "V2230", "Y21", "Y33s"],
    "Realme": ["RMX3263", "RMX3511", "RMX3624", "RMX3085"],
    "Infinix": ["X6826", "X6812", "X669", "Hot 12"],
    "Tecno": ["KG5k", "KH6", "Spark 10", "Camon 20"],
    "Huawei": ["ELS-N04", "JNY-LX1", "ANE-LX1", "VOG-L29"],
    "Nokia": ["TA-1234", "G21", "C21", "X20"],
    "OnePlus": ["LE2111", "DN2103", "NE2213", "CPH2417"],
    "Google": ["Pixel 6", "Pixel 7", "Pixel 6a", "Pixel 8"],
}
BRAND_WEIGHTS = ["Samsung", "Samsung", "Xiaomi", "Xiaomi", "Oppo", "Vivo",
                 "Realme", "Infinix", "Tecno", "Samsung", "Xiaomi", "OnePlus"]
ANDROID_VERSIONS = ["10", "11", "12", "13", "14", "15"]
LOCALES = {
    "PK": [("en_PK", "Zong"), ("en_PK", "Jazz"), ("en_PK", "Telenor PK"),
           ("ur_PK", "Jazz")],
    "IN": [("en_IN", "Jio"), ("en_IN", "Airtel"), ("hi_IN", "Jio")],
    "BD": [("en_US", "Grameenphone"), ("bn_BD", "Robi")],
    "ID": [("id_ID", "Telkomsel"), ("en_ID", "Indosat")],
    "NG": [("en_NG", "MTN"), ("en_NG", "Airtel")],
    "PH": [("en_PH", "Globe"), ("fil_PH", "Smart")],
    "US": [("en_US", "Verizon"), ("en_US", "T-Mobile"), ("en_US", "AT&T")],
    "VN": [("vi_VN", "Viettel"), ("en_VN", "Vinaphone")],
}
FB_VERSIONS = ["438.0.0.0.0", "442.1.0.0.0", "445.0.0.0.0", "449.0.0.0.0",
               "452.0.0.0.0", "456.0.0.0.0"]
FB_BUILDS = ["123456789", "234567890", "345678901", "456789012"]


def _rng(rng: random.Random | None) -> random.Random:
    return rng or random


def get_locale_and_carrier(country: str = "PK",
                           rng: random.Random | None = None):
    rng = _rng(rng)
    options = LOCALES.get(country.upper(), LOCALES["PK"])
    return rng.choice(options)


def get_weighted_brand(rng: random.Random | None = None) -> str:
    return _rng(rng).choice(BRAND_WEIGHTS)


def get_device_for_brand(brand: str,
                          rng: random.Random | None = None) -> str:
    return _rng(rng).choice(BRANDS.get(brand, BRANDS["Samsung"]))


def get_android_version(rng: random.Random | None = None) -> str:
    return _rng(rng).choice(ANDROID_VERSIONS)


def generate_device_model_with_tier(rng: random.Random | None = None):
    """Return (brand, model, tier) where tier is 'low'/'mid'/'high'."""
    rng = _rng(rng)
    brand = get_weighted_brand(rng)
    model = get_device_for_brand(brand, rng)
    tier = rng.choices(["low", "mid", "high"], weights=[2, 5, 3])[0]
    return brand, model, tier


def get_resolution_for_tier(tier: str) -> str:
    return {"low": "720x1600", "mid": "1080x2400",
            "high": "1440x3088"}.get(tier, "1080x2400")


def generate_fb_version_data(rng: random.Random | None = None):
    rng = _rng(rng)
    return rng.choice(FB_VERSIONS), rng.choice(FB_BUILDS)


def _randomize_fbbv(rng: random.Random | None = None) -> str:
    return str(_rng(rng).randint(100000000, 999999999))


def _get_smart_fbdm(brand: str, model: str, tier: str,
                    rng: random.Random | None = None) -> str:
    rng = _rng(rng)
    density = {"low": "2.0", "mid": "2.75", "high": "3.5"}.get(tier, "2.75")
    width, height = get_resolution_for_tier(tier).split("x")
    return (f"{{density={density},width={width},height={height},"
            f"model={model},brand={brand}}}")


def _fb_app_ua(app: str, country: str = "PK",
               rng: random.Random | None = None) -> str:
    rng = _rng(rng)
    brand, model, tier = generate_device_model_with_tier(rng)
    fbav, _ = generate_fb_version_data(rng)
    fbbv = _randomize_fbbv(rng)
    locale, carrier = get_locale_and_carrier(country, rng)
    android = get_android_version(rng)
    fbdm = _get_smart_fbdm(brand, model, tier, rng)
    return (f"[FBAN/FB4A;FBAV/{fbav};FBBV/{fbbv};FBDM/{fbdm};"
            f"FBLC/{locale};FBRV/0;FBCR/{carrier};FBMF/{brand};"
            f"FBBD/{brand};FBPN/{app};FBDV/{model};FBSV/{android};"
            f"FBOP/1;FBCA/arm64-v8a:;]")


def generate_facebook_katana_user_agent(country: str = "PK",
                                        rng: random.Random | None = None) -> str:
    return _fb_app_ua("com.facebook.katana", country, rng)


def generate_facebook_orca_user_agent(country: str = "PK",
                                      rng: random.Random | None = None) -> str:
    return _fb_app_ua("com.facebook.orca", country, rng)


def generate_dalvik_user_agent(country: str = "PK",
                               rng: random.Random | None = None) -> str:
    rng = _rng(rng)
    _, model, _ = generate_device_model_with_tier(rng)
    android = get_android_version(rng)
    build = f"SP1A.{rng.randint(100000, 999999)}.{rng.randint(1, 99)}"
    return f"Dalvik/2.1.0 (Linux; U; Android {android}; {model} Build/{build})"


def generate_iphone_user_agent(rng: random.Random | None = None) -> str:
    rng = _rng(rng)
    ios = rng.choice(["16.7", "17.2", "17.5", "18.0", "18.1"])
    model = rng.choice(["iPhone14,2", "iPhone15,2", "iPhone13,2"])
    return (f"Mozilla/5.0 (iPhone; CPU iPhone OS {ios.replace('.', '_')} "
            f"like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
            f"Mobile/15E148 [{model}]")


def generate_mozilla_user_agent(rng: random.Random | None = None) -> str:
    rng = _rng(rng)
    _, model, _ = generate_device_model_with_tier(rng)
    android = get_android_version(rng)
    chrome = rng.choice(["120.0.6099.144", "124.0.6367.82", "126.0.6478.122"])
    return (f"Mozilla/5.0 (Linux; Android {android}; {model}) "
            f"AppleWebKit/537.36 (KHTML, like Gecko) "
            f"Chrome/{chrome} Mobile Safari/537.36")


def generate_facebook_user_agent(country: str = "PK",
                                 rng: random.Random | None = None) -> str:
    """Default Facebook UA: Katana most of the time, Orca sometimes."""
    rng = _rng(rng)
    if rng.random() < 0.25:
        return generate_facebook_orca_user_agent(country, rng)
    return generate_facebook_katana_user_agent(country, rng)


def generate_api1_ua(country: str = "PK",
                     rng: random.Random | None = None) -> str:
    return generate_facebook_katana_user_agent(country, rng)


def generate_api2_ua(country: str = "PK",
                     rng: random.Random | None = None) -> str:
    return generate_dalvik_user_agent(country, rng)


def generate_api3_ua(country: str = "PK",
                     rng: random.Random | None = None) -> str:
    return generate_mozilla_user_agent(rng)


# --- Compatibility names matching the recovered function inventory ---
def generate_user_agent(country: str = "PK",
                        rng: random.Random | None = None) -> str:
    return generate_facebook_user_agent(country, rng)


def W_useragent(country: str = "PK") -> str:
    return generate_facebook_user_agent(country)


def M4Ua(country: str = "PK") -> str:
    return generate_facebook_katana_user_agent(country)


class UserAgentGenerator:
    """Stateful generator; mirrors the recovered class surface."""

    def __init__(self, country: str = "PK", seed: int | None = None):
        self.country = country
        self.rng = random.Random(seed)

    def get_locale_and_carrier(self):
        return get_locale_and_carrier(self.country, self.rng)

    def get_weighted_brand(self):
        return get_weighted_brand(self.rng)

    def generate_device_model_with_tier(self):
        return generate_device_model_with_tier(self.rng)

    def get_resolution_for_tier(self, tier):
        return get_resolution_for_tier(tier)

    def generate_fb_version_data(self):
        return generate_fb_version_data(self.rng)

    def generate_facebook_user_agent(self):
        return generate_facebook_user_agent(self.country, self.rng)

    def generate_dalvik_user_agent(self):
        return generate_dalvik_user_agent(self.country, self.rng)

    def generate_iphone_user_agent(self):
        return generate_iphone_user_agent(self.rng)

    def generate_mozilla_user_agent(self):
        return generate_mozilla_user_agent(self.rng)

    def generate_facebook_orca_user_agent(self):
        return generate_facebook_orca_user_agent(self.country, self.rng)

    def generate_facebook_katana_user_agent(self):
        return generate_facebook_katana_user_agent(self.country, self.rng)

    def generate_user_agent(self):
        return generate_user_agent(self.country, self.rng)


class SmartUAGenerator(UserAgentGenerator):
    """Smart variant: API-specific UAs (api1/katana, api2/dalvik, api3/mozilla)."""

    def get_brand_device(self):
        brand = self.get_weighted_brand()
        return brand, get_device_for_brand(brand, self.rng)

    def get_android_version(self):
        return get_android_version(self.rng)

    def get_smart_fbdm(self):
        brand, model, tier = self.generate_device_model_with_tier()
        return _get_smart_fbdm(brand, model, tier, self.rng)

    def _randomize_fbbv(self):
        return _randomize_fbbv(self.rng)

    def generate_api1_ua(self):
        return generate_api1_ua(self.country, self.rng)

    def generate_api2_ua(self):
        return generate_api2_ua(self.country, self.rng)

    def generate_api3_ua(self):
        return generate_api3_ua(self.country, self.rng)
