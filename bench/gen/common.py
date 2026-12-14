"""Shared fake-data helpers. Everything here is invented: names are random pairs,
phone numbers sit in the 555-01xx range reserved for fiction, emails use example.* domains,
and card numbers start with the 4000 test prefix."""
from __future__ import annotations

import random
from datetime import date, timedelta

FIRST = ["Amara", "Liam", "Sofia", "Wei", "Priya", "Mateo", "Hannah", "Kwame", "Yuki", "Olivia",
         "Diego", "Fatima", "Noah", "Elena", "Ravi", "Grace", "Tomas", "Aisha", "Lucas", "Mei",
         "Samuel", "Ingrid", "Omar", "Chloe", "Daniel", "Nadia", "Ethan", "Zara", "Hiro", "Leah"]
LAST = ["Okafor", "Bennett", "Garcia", "Chen", "Sharma", "Rossi", "Muller", "Mensah", "Tanaka",
        "Walsh", "Herrera", "Haddad", "Kowalski", "Novak", "Iyer", "Lindqvist", "Brennan",
        "Abubakar", "Silva", "Park", "Whitfield", "Moreau", "Petrov", "Adeyemi", "Castillo",
        "Nakamura", "Fischer", "Osei", "Dubois", "Kaplan"]
STREETS = ["Maple Ave", "Cedar Lane", "Harbor Rd", "Willow St", "Summit Dr", "Birch Ct",
           "Lakeview Blvd", "Orchard Way", "Granite St", "Juniper Pl"]
CITIES = [("Springfield", "IL", "62704"), ("Riverton", "WY", "82501"), ("Fairview", "OR", "97024"),
          ("Clayton", "MO", "63105"), ("Ashland", "KY", "41101"), ("Milford", "CT", "06460"),
          ("Georgetown", "TX", "78626"), ("Salem", "NH", "03079")]


def person(rng: random.Random) -> dict:
    first, last = rng.choice(FIRST), rng.choice(LAST)
    city, st, zp = rng.choice(CITIES)
    return {
        "first": first, "last": last, "name": f"{first} {last}",
        "street": f"{rng.randint(12, 9890)} {rng.choice(STREETS)}",
        "city": city, "state": st, "zip": zp,
        "phone": f"({rng.randint(201, 989)}) 555-01{rng.randint(0, 99):02d}",
        "email": f"{first.lower()}.{last.lower()}{rng.randint(1, 99)}@example.com",
    }


def rand_date(rng: random.Random, start: date, end: date) -> date:
    return start + timedelta(days=rng.randint(0, (end - start).days))


def luhn_card(rng: random.Random) -> str:
    """16-digit number on the 4000 test prefix that passes the Luhn check."""
    digits = [4, 0, 0, 0] + [rng.randint(0, 9) for _ in range(11)]
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    digits.append((10 - total % 10) % 10)
    s = "".join(map(str, digits))
    return " ".join(s[i:i + 4] for i in range(0, 16, 4))


def money(x) -> str:
    return f"{x:,.2f}"
