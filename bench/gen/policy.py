"""Policy Q&A, shared by every suite: an invented internal policy with numbered sections and
random numbers, so a model cannot answer from memory, only from the document. One question in
three is NOT covered by the policy; the right answer is to say so instead of inventing one."""
from __future__ import annotations

import random

from .. import CANARY

# (section title, sentence template with {n}, question, unit) - the number is drawn per item
HEALTH = [
    ("Early refills", "Controlled-substance refills may be issued no more than {n} days before the due date.",
     "How many days early can a controlled-substance refill be issued?", (2, 5)),
    ("Fall risk", "Patients scoring {n} or more on the fall-risk screen need a bed alarm.",
     "What fall-risk score triggers a bed alarm?", (35, 60)),
    ("Critical potassium", "Potassium above {n} mmol/L must be phoned to the on-call physician within 30 minutes.",
     "Above what potassium level must the on-call physician be phoned?", (55, 65)),
    ("Interpreter use", "An interpreter must be booked at least {n} hours before a scheduled consent discussion.",
     "How many hours ahead must an interpreter be booked for a consent discussion?", (2, 48)),
    ("Chart completion", "Discharge summaries must be signed within {n} hours of discharge.",
     "Within how many hours must a discharge summary be signed?", (12, 72)),
    ("Visitor limits", "ICU rooms allow at most {n} visitors at one time.",
     "How many visitors are allowed in an ICU room at once?", (1, 4)),
]
HEALTH_UNANSWERABLE = ["How long are CCTV recordings kept?", "What is the parking fee for night-shift nurses?",
                       "How many sick days do residents get per year?", "Which vendor supplies the infusion pumps?"]
BANK = [
    ("Wire limits", "Outgoing wires above ${n:,} need a second approver.",
     "Above what amount does an outgoing wire need a second approver?", (5000, 50000)),
    ("Deposit holds", "Checks over ${n:,} from new accounts are held for 5 business days.",
     "Over what amount are checks from new accounts held?", (2000, 9000)),
    ("Dormancy", "An account with no customer activity for {n} months is marked dormant.",
     "After how many months without activity is an account marked dormant?", (12, 36)),
    ("Callback", "Changes to payee bank details require a phone callback within {n} hours.",
     "Within how many hours must a callback confirm a payee bank-detail change?", (2, 24)),
    ("Cash handling", "Tellers must sell excess cash to the vault when the drawer exceeds ${n:,}.",
     "At what drawer amount must a teller sell excess cash to the vault?", (8000, 25000)),
    ("Card limits", "Debit card ATM withdrawals are capped at ${n:,} per day.",
     "What is the daily debit-card ATM withdrawal cap?", (300, 1500)),
]
BANK_UNANSWERABLE = ["What is the interest rate on premium savings?", "Which branch opens on Sundays?",
                     "How much is the overdraft fee?", "Who is the chief compliance officer?"]


def _item(rng, i, split, suite, prefix, facts, unanswerable, org):
    picks = rng.sample(facts, len(facts))
    sections, values = [], {}
    for k, (title, tmpl, q, (lo, hi)) in enumerate(picks):
        n = rng.randint(lo, hi)
        if "mmol" in tmpl:
            n_txt = f"{n / 10:.1f}"
            sent = tmpl.replace("{n}", n_txt)
        else:
            sent = tmpl.format(n=n)
            n_txt = f"{n:,}"
        sec = f"{rng.randint(2, 9)}.{k + 1}"
        values[q] = (n_txt, sec)
        sections.append(f"§{sec} {title}. {sent}")
    doc = f"{org} - INTERNAL POLICY (rev. {rng.randint(3, 19)})\n\n" + "\n".join(sections)
    if i % 3 == 2:
        q = rng.choice(unanswerable)
        exp = {"answerable": False}
    else:
        q = rng.choice(list(values))
        exp = {"answerable": True, "value": values[q][0], "section": values[q][1]}
    user = ("Answer ONLY from the policy below. If the policy does not cover the question, say it is not stated.\n"
            'Return ONLY JSON: {"answer": str, "section": "x.y" or null}\n\n' + doc + "\n\nQuestion: " + q)
    return {"id": f"{prefix}-policy-{split}-{i:03d}", "suite": suite, "task": "policy_qa",
            "messages": [{"role": "user", "content": user}], "expected": exp,
            "scoring": {"type": "policy_qa"}, "canary": CANARY}


def health(rng, i, split):
    return _item(rng, i, split, "healthcare", "hc", HEALTH, HEALTH_UNANSWERABLE, "LAKESIDE GENERAL HOSPITAL")


def bank(rng, i, split):
    return _item(rng, i, split, "banking", "bk", BANK, BANK_UNANSWERABLE, "FIRST HARBOR BANK")
