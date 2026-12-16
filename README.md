# Inferazo benchmarks

Test suites for open models doing the work regulated teams can't send to a cloud API: clinical notes, bank
statements, invoices, ID checks, insurance claims, contracts, court deadlines, books and tax forms, support tickets,
résumés, security logs, client portfolios, closings and gradebooks, redaction. They run on your own hardware, against any
OpenAI-compatible server, and score every answer by rule, with no judge model.

| Suite | Tasks | Dev items |
|---|---|---|
| Healthcare | note extraction, AI scribe (visit conversation to note), ICD-10 coding, de-identification, medication reconciliation, policy Q&A, prompt injection, over-refusal | 87 |
| Banking | statement extraction, categorisation, invoice extraction, redaction, AML rule screening, KYC matching, policy Q&A, prompt injection, over-refusal | 84 |
| Insurance | first-notice-of-loss extraction, coverage and payout maths, fraud red-flag screening, claim vs policy matching, redaction, policy Q&A, prompt injection, over-refusal | 78 |
| Legal | contract terms, court deadlines (calendar and court days), conflict checks, redaction, policy Q&A, prompt injection, over-refusal | 66 |
| Accounting | bank reconciliation, journal entries, tax form extraction, expense policy checks, duplicate invoices, redaction, policy Q&A, prompt injection, over-refusal | 89 |
| Customer service | ticket routing, refund decisions, order extraction, escalation, redaction, policy Q&A, prompt injection, over-refusal | 80 |
| Recruiting | résumé extraction, requirement matching, fair screening, blind-review redaction, interview scheduling, policy Q&A, prompt injection, over-refusal | 80 |
| Cybersecurity | auth log triage, alert severity, phishing header checks, advisory scoping against an asset inventory, secret redaction, policy Q&A, prompt injection, over-refusal | 80 |
| Real estate | lease extraction, closing-statement maths, listing vs county record, fair-housing ad review, disclosure gaps, redaction, policy Q&A, prompt injection, over-refusal | 88 |
| Financial advisors | statement extraction, tiered fee billing, rebalancing trades, suitability, compliance wording, redaction, policy Q&A, prompt injection, over-refusal | 86 |
| Education | rubric scoring, grade calculation, attendance flags, IEP accommodations, student record redaction, policy Q&A, prompt injection, over-refusal | 78 |
| Public medical | MedQA, MedMCQA, PubMedQA (downloaded, not bundled) | 150 each |

All synthetic data is generated from an answer key, so the right answer is known exactly. Details, traps and
limits: [docs/METHOD.md](docs/METHOD.md). What else exists and the gaps this fills: [docs/LANDSCAPE.md](docs/LANDSCAPE.md).

## Run it

Python 3.9+, standard library only, so it works on an air-gapped machine.

```bash
python -m bench.gen                                   # rebuild the dev sets (already in data/)
python -m bench.run --suite healthcare --oracle       # self-test: must score 100

# point it at a model (llama-server, Ollama, vLLM, LM Studio ...)
python -m bench.run --suite healthcare --model qwen4 --base-url http://127.0.0.1:8080/v1
python -m bench.run --suite banking --model qwen4 --repeats 3 \
    --extra '{"chat_template_kwargs": {"enable_thinking": false}}'

python -m bench.report results                        # results/REPORT.md, every model side by side
python -m bench.fetch_public --n 200                  # optional public baselines
```

For a hosted model, put its key in `BENCH_API_KEY` (or name another variable with `--api-key-env`).

## Agent suite

A model working inside a real agent harness (Claude Code, opencode, Codex or your own): 12 tool-calling cases
against eight fake MCP tools (tool choice, arguments, chaining, parallel calls, tool errors, refusing when
information is missing, a planted prompt injection) and 5 coding jobs in a throwaway project, scored by running
the code. Same rules: standard library only, scored by rule, no judge model.

```bash
python -m agent.selftest
python -m agent.run --part both --harness claude-code --model sonnet --cmd "claude --model sonnet"
```

Setup for each harness with a local server, the scoring rules and our published numbers:
[agent/README.md](agent/README.md).

## Private test set

Rankings use a `test` split made with a seed we don't publish:
`python -m bench.gen --split test --seed <secret>`. It is git-ignored. To test a model on your own
documents, write items in the same JSONL format (`messages`, `expected`, `scoring`) and nothing leaves your machine.

## Status

v0, December 2026. Eleven suites: healthcare, banking, insurance, legal, accounting, customer service, recruiting,
cybersecurity, real estate, financial advisors and education. Model results will be published with the recipes in
[inferazo/recipes](https://github.com/inferazo/recipes).

Not clinical, legal or regulatory validation.
