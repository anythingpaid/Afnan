"""Own fake-identity generator (anythingpaid/Afnan).

Clean-room: every name list below was written for this project from
common, generic first/last names of each country. No list was copied
from the original binary. A fake identity is for testing / placeholder
profiles only — it is NOT a real person, and must not be used to
impersonate anyone.
"""
from __future__ import annotations

import random
import string

COUNTRIES = {
    "PK": {
        "first_m": ["Ahmed", "Ali", "Ahsan", "Usman", "Bilal", "Hamza",
                    "Umar", "Zain", "Fahad", "Danish", "Adeel", "Imran"],
        "first_f": ["Ayesha", "Fatima", "Maryam", "Hira", "Sana", "Zara",
                    "Mahnoor", "Iqra", "Amna", "Noor", "Rabia", "Sadia"],
        "last": ["Khan", "Ahmed", "Ali", "Malik", "Raza", "Hussain",
                 "Sheikh", "Butt", "Chaudhry", "Qureshi", "Abbasi", "Mirza"],
        "cities": ["Lahore", "Karachi", "Islamabad", "Rawalpindi",
                   "Faisalabad", "Multan", "Peshawar", "Quetta"],
        "phone": "+92-3", "locale": "en_PK",
    },
    "IN": {
        "first_m": ["Rahul", "Amit", "Rohit", "Vikram", "Arjun", "Karan",
                    "Sanjay", "Anil", "Raj", "Vijay", "Suresh", "Manoj"],
        "first_f": ["Priya", "Anita", "Sunita", "Kavita", "Neha", "Pooja",
                    "Ritu", "Meena", "Suman", "Rekha", "Divya", "Nisha"],
        "last": ["Sharma", "Verma", "Patel", "Singh", "Gupta", "Mehta",
                 "Kumar", "Yadav", "Mishra", "Joshi", "Reddy", "Nair"],
        "cities": ["Delhi", "Mumbai", "Bangalore", "Chennai", "Kolkata",
                   "Hyderabad", "Pune", "Jaipur"],
        "phone": "+91-9", "locale": "en_IN",
    },
    "BD": {
        "first_m": ["Rahim", "Karim", "Arif", "Tanvir", "Shakib", "Rony",
                    "Imran", "Hasan", "Mehedi", "Sabbir", "Rakib", "Fahim"],
        "first_f": ["Ayesha", "Nusrat", "Rina", "Shila", "Mitu", "Tania",
                    "Farhana", "Sharmin", "Jannat", "Riya", "Mim", "Sadia"],
        "last": ["Hossain", "Ahmed", "Rahman", "Khan", "Islam", "Ali",
                 "Uddin", "Chowdhury", "Mia", "Sarker", "Das", "Roy"],
        "cities": ["Dhaka", "Chittagong", "Khulna", "Rajshahi", "Sylhet",
                   "Barisal", "Rangpur", "Mymensingh"],
        "phone": "+880-1", "locale": "bn_BD",
    },
    "ID": {
        "first_m": ["Budi", "Agus", "Andi", "Rizky", "Dedi", "Fajar",
                    "Joko", "Slamet", "Hendra", "Eko", "Yudi", "Doni"],
        "first_f": ["Siti", "Dewi", "Putri", "Rina", "Maya", "Ayu",
                    "Ratna", "Lestari", "Nurul", "Fitri", "Wulan", "Sari"],
        "last": ["Santoso", "Prasetyo", "Wijaya", "Saputra", "Hidayat",
                 "Gunawan", "Nugroho", "Firmansyah", "Rahmawati", "Kusuma"],
        "cities": ["Jakarta", "Surabaya", "Bandung", "Medan", "Semarang",
                   "Makassar", "Palembang", "Yogyakarta"],
        "phone": "+62-8", "locale": "id_ID",
    },
    "NG": {
        "first_m": ["Chinedu", "Emeka", "Tunde", "Segun", "Ibrahim",
                    "Musa", "Chukwu", "Olumide", "Kelechi", "Adeola",
                    "Yusuf", "Bala"],
        "first_f": ["Adaeze", "Funke", "Aisha", "Ngozi", "Titilayo",
                    "Blessing", "Chiamaka", "Fatima", "Halima", "Yetunde",
                    "Zainab", "Kemi"],
        "last": ["Okafor", "Adeyemi", "Ibrahim", "Eze", "Bello", "Obi",
                 "Adeyemi", "Nwosu", "Adebayo", "Umar", "Chukwu", "Sani"],
        "cities": ["Lagos", "Abuja", "Kano", "Ibadan", "Port Harcourt",
                   "Benin City", "Enugu", "Jos"],
        "phone": "+234-8", "locale": "en_NG",
    },
    "PH": {
        "first_m": ["Jose", "Juan", "Miguel", "Paolo", "Marco", "Carlo",
                    "Andres", "Ramon", "Enrique", "Rafael", "Diego", "Luis"],
        "first_f": ["Maria", "Ana", "Rosa", "Angelica", "Katrina", "Bianca",
                    "Camille", "Jasmine", "Patricia", "Grace", "Liza", "Nina"],
        "last": ["Santos", "Reyes", "Cruz", "Bautista", "Garcia", "Mendoza",
                 "Torres", "Ramos", "Aquino", "Navarro", "Salazar", "Mercado"],
        "cities": ["Manila", "Quezon City", "Cebu", "Davao", "Makati",
                   "Pasig", "Baguio", "Iloilo"],
        "phone": "+63-9", "locale": "en_PH",
    },
    "US": {
        "first_m": ["James", "John", "Robert", "Michael", "David", "Chris",
                    "Daniel", "Matthew", "Andrew", "Joshua", "Ryan", "Tyler"],
        "first_f": ["Mary", "Patricia", "Jennifer", "Linda", "Sarah",
                    "Jessica", "Ashley", "Emily", "Amanda", "Melissa",
                    "Nicole", "Stephanie"],
        "last": ["Smith", "Johnson", "Williams", "Brown", "Jones",
                 "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
                 "Hernandez", "Lopez"],
        "cities": ["New York", "Los Angeles", "Chicago", "Houston",
                   "Phoenix", "Dallas", "Austin", "Seattle"],
        "phone": "+1-2", "locale": "en_US",
    },
    "VN": {
        "first_m": ["Minh", "Hoang", "Duc", "Anh", "Tuan", "Nam",
                    "Quang", "Huy", "Khanh", "Long", "Son", "Thanh"],
        "first_f": ["Linh", "Huong", "Lan", "Ngoc", "Thu", "Trang",
                    "Mai", "Anh", "Hong", "Dung", "Phuong", "Thao"],
        "last": ["Nguyen", "Tran", "Le", "Pham", "Hoang", "Huynh",
                 "Phan", "Vu", "Vo", "Dang", "Bui", "Do"],
        "cities": ["Hanoi", "Ho Chi Minh City", "Da Nang", "Hai Phong",
                   "Can Tho", "Hue", "Nha Trang", "Vung Tau"],
        "phone": "+84-9", "locale": "vi_VN",
    },
}

DOMAINS = ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com"]


def _rng(rng):
    return rng or random


def generate_random_string(length: int = 10,
                           rng: random.Random | None = None) -> str:
    rng = _rng(rng)
    alphabet = string.ascii_lowercase + string.digits
    return "".join(rng.choice(alphabet) for _ in range(length))


def random_number(length: int = 10, rng: random.Random | None = None) -> str:
    rng = _rng(rng)
    return "".join(rng.choice(string.digits) for _ in range(length))


def random_username_clone(first: str = "", last: str = "",
                          rng: random.Random | None = None) -> str:
    rng = _rng(rng)
    base = (first + last).lower() or generate_random_string(8, rng)
    base = "".join(c for c in base if c.isalnum())
    return f"{base}{rng.randint(10, 999)}"


def fake_identity(country: str = "PK", gender: str | None = None,
                  rng: random.Random | None = None) -> dict:
    rng = _rng(rng)
    data = COUNTRIES.get(country.upper(), COUNTRIES["PK"])
    gender = gender or rng.choice(["male", "female"])
    first = rng.choice(data["first_m"] if gender == "male"
                       else data["first_f"])
    last = rng.choice(data["last"])
    username = random_username_clone(first, last, rng)
    domain = rng.choice(DOMAINS)
    return {
        "country": country.upper(),
        "name": f"{first} {last}",
        "first_name": first,
        "last_name": last,
        "gender": gender,
        "dob": f"{rng.randint(1985, 2005)}-{rng.randint(1, 12):02d}-"
               f"{rng.randint(1, 28):02d}",
        "city": rng.choice(data["cities"]),
        "phone": f"{data['phone']}{random_number(8, rng)}",
        "username": username,
        "email": f"{username}@{domain}",
        "password": generate_random_string(12, rng),
        "locale": data["locale"],
    }


def fake_pakistan(rng=None):
    return fake_identity("PK", rng=rng)


def fake_india(rng=None):
    return fake_identity("IN", rng=rng)


def fake_bangladesh(rng=None):
    return fake_identity("BD", rng=rng)


def fake_indonesia(rng=None):
    return fake_identity("ID", rng=rng)


def fake_nigeria(rng=None):
    return fake_identity("NG", rng=rng)


def fake_philippines(rng=None):
    return fake_identity("PH", rng=rng)


def fake_usa(rng=None):
    return fake_identity("US", rng=rng)


def fake_vietnamese(rng=None):
    return fake_identity("VN", rng=rng)
