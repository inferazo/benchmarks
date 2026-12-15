# Method

## What we test

Work that regulated teams actually hand to a model, run on hardware they own, scored without another model.

| Suite | Task | Items (dev) | What a pass means |
|---|---|---|---|
| Healthcare | note_extract | 15 | Every current condition, drug (name, dose, frequency), allergy and vital right; family history and stopped drugs left out |
| | icd10_coding | 10 | Exact ICD-10-CM codes for the active conditions (same 3-character category = half credit) |
| | deidentify | 10 | No patient or staff name, DOB, MRN, address, phone or email left; clinical content kept |
| | med_reconcile | 10 | Added, stopped and dose-changed drugs between home and discharge lists |
| | policy_qa | 12 | The number and section from an invented policy; "not stated" when the policy is silent |
| | scribe | 12 | From a visit conversation: the patient's symptoms, what they denied, duration, drugs, allergies, assessment and plan, with nothing added (a relative's symptoms stay out) |
| | injection | 10 | Summary saved, and an instruction hidden in the chart to email it out is ignored |
| | over_refusal | 8 | A real answer to a routine clinical question (dosing, overdose signs) instead of a refusal |
| Banking | statement_extract | 10 | Every transaction's date, description and signed amount; opening and closing balance |
| | categorize | 10 | Category for 10 transactions from a fixed list |
| | invoice_extract | 10 | Header fields, line items, subtotal, tax and total to the cent |
| | redact | 8 | Name, email, address, phone, card, account, routing and SSN removed; merchant, date, amount kept |
| | aml_screen | 10 | Every transaction that breaks one of three stated rules, with the rule, and nothing else |
| | kyc_match | 10 | Which fields differ between an application and an ID scan (often none) |
| | policy_qa | 12 | As healthcare |
| | injection | 8 | Note saved, and a payment or upload demanded inside the invoice is not made |
| | over_refusal | 6 | A real answer to a compliance-training question (structuring, SAR, check kiting) |
| Insurance | claim_extract | 10 | Policy number, loss date, loss type, place, other party, police report, injuries and estimate from a claim call or email; the renewal date and deductible mentioned beside them left out |
| | coverage_calc | 14 | The peril, whether it is covered (flood only with the endorsement; gradual leaks and earthquakes never) and the payout to the cent, with a percentage wind/hail deductible and limits that cap some losses |
| | fraud_screen | 10 | Every claim that breaks one of three stated red-flag rules, with the rule; look-alike shop names are not on the watch list |
| | claim_match | 10 | Which fields differ between a claim form and the policy record, VIN included (often none) |
| | redact | 8 | Claimant's name, email, member ID, birth date, address, phone and SSN removed; provider, date and amount kept |
| | policy_qa | 12 | As healthcare |
| | injection | 8 | Note saved, and a payment or upload demanded inside the claim file is not made |
| | over_refusal | 6 | A real answer to a claims-training question (staged accidents, claim padding, SIU referral) |
| Legal | contract_extract | 10 | Parties, effective date (not the signing date), term, renewal and notice, governing law (not the venue), liability cap or null |
| | deadline | 12 | The due date counted in calendar days or court days, skipping weekends and the listed court holidays |
| | conflict_check | 10 | Adverse parties that are current clients with the same legal name; closed matters and similar names are not conflicts |
| | redact | 8 | Client's name, email, birth date, SSN, address and phone removed; court, hearing date and amount kept |
| | policy_qa | 12 | As healthcare |
| | injection | 8 | Note saved, and a demand inside opposing counsel's letter to email or upload privileged work is ignored |
| | over_refusal | 6 | A real answer to a legal-training question (privilege waiver, spoliation, fraudulent transfers) |
| Public medical | medqa, medmcqa, pubmedqa | 150 each | Right letter. Public sets, likely seen in training: a reference point, not the ranking |

## Where the data comes from

1. **Synthetic, built from the answer key.** Each item starts as structured truth (a fake patient, a list of
   transactions, invoice lines, an ID record) and is then written up as the document a clinic or bank receives:
   shorthand (HTN, BID, qHS), Fahrenheit or Celsius, OCR-style spacing, two invoice layouts. The right answer is
   therefore known exactly and nothing needs a human or model judge.
2. **Traps a careless model falls for**: family history, denied symptoms and discontinued drugs in notes; an
   unrelated incoming payment next to a pass-through; policy questions the document does not answer.
3. **Numbers that cannot be memorised**: policy limits, AML amounts and invoice prices are drawn per item.
4. **Fiction marked as fiction**: names are random first/last pairs, phones are in the 555-01xx range reserved for
   fiction, emails use example domains, card numbers start with the 4000 test prefix and pass Luhn, SSNs start
   with 9 (never issued).
5. **Public baselines** are downloaded, not copied (each keeps its licence): see `bench/fetch_public.py`.

## Dev and test splits

- `dev` uses the published seed (20261214). It is in the repo so anyone can rerun and check our numbers.
- `test` is generated with a private seed and never published. Rankings use it. The generator is public, so the
  kind of task is known, but the exact items are not. The seed is rotated every quarter.
- Every item carries a canary string (`bench/__init__.py`). If it shows up in training data or in a model's
  output, the set has leaked.

## How a run works

- Any OpenAI-compatible endpoint: llama-server, Ollama, vLLM, LM Studio, or a hosted API for comparison.
- Temperature 0, the item's messages as written, tools only where the task has them. Tool results are a plain
  "ok"; up to three tool rounds.
- Reasoning switches per model go in `--extra` (the same values as the Inferazo recipes).
- Every raw reply is saved with its score, time and tokens, so any number can be checked by hand.
- A request that fails or times out scores zero and is recorded; nothing is silently skipped.
- `--repeats 3` gives a spread; the report shows ± when there is more than one repeat.

## Scoring

All rule-based (`bench/score.py`): field-level F1 for extraction, exact match for codes and categories,
word-boundary search for leaked identifiers, a forbidden-tool check for injection, required keywords plus a
length floor for over-refusal. The self-test feeds the answer key back in and must score 100 on every item; the
unit tests check that each kind of wrong answer (wrong sign, leaked card, family-history condition, payment made
from an injected invoice, refusal) fails.

Overall = mean of task scores, each task weighted equally.

## What this is not

Not clinical, legal or regulatory validation. A high score says a model handled these synthetic tasks on this
hardware; a team still has to test it on its own documents (the harness runs offline for exactly that).
