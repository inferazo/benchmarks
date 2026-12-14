# Landscape: industry LLM benchmarks, local-model evals, and private-AI vendors

Snapshot taken 2026-12-14. Star, download and "last update" figures come from the GitHub API (`gh api repos/...`, `pushed_at`) and the Hugging Face API (`/api/datasets/<id>`: 30-day downloads, `lastModified`) on that day. **[unverified]** marks claims I could not confirm from a primary source. "Size" figures marked *(paper)* come from the cited paper and were not recounted.

---

## 1. Existing benchmarks and datasets

### 1a. Medical

| Benchmark | What it measures | Size | Licence / commercial use | Synthetic? | Last update · popularity |
|---|---|---|---|---|---|
| MedQA (USMLE) [repo](https://github.com/jind11/MedQA), [HF](https://huggingface.co/datasets/GBaker/MedQA-USMLE-4-options) | Board-exam MCQ | 12,723 EN questions *(paper, [arXiv 2009.13081](https://arxiv.org/abs/2009.13081))* | Repo MIT; HF copy CC-BY-4.0; `bigbio/med_qa` says "unknown" ([HF](https://huggingface.co/datasets/bigbio/med_qa)) | No (exam questions) | Repo 2022-12, 412★; HF 55.7k dl |
| MedMCQA [repo](https://github.com/medmcqa/medmcqa), [HF](https://huggingface.co/datasets/openlifescienceai/medmcqa) | Indian entrance-exam MCQ | 194k (repo description) | Apache-2.0 (HF) – commercial OK | No | 2024-01; 96.9k dl |
| PubMedQA [repo](https://github.com/pubmedqa/pubmedqa), [HF](https://huggingface.co/datasets/qiaojin/PubMedQA) | Yes/no/maybe over abstracts | 1k expert-labelled + 211k generated *(paper, [arXiv 1909.06146](https://arxiv.org/abs/1909.06146))* | MIT | Partly | 2024-03; 51k dl |
| HealthBench [HF](https://huggingface.co/datasets/openai/healthbench), [simple-evals](https://github.com/openai/simple-evals) | Multi-turn health conversations, physician rubrics | 5,000 conversations, 262 physicians ([OpenAI](https://openai.com/index/healthbench/)) | MIT | Partly synthetic conversations | 2025-08; 9.3k dl. **Graded by GPT-4.1** (model-graded, not exact) |
| MedHELM ([paper](https://arxiv.org/abs/2505.23802), [Stanford HAI](https://hai.stanford.edu/news/holistic-evaluation-of-large-language-models-for-medical-applications)) | 121 clinical tasks in 5 categories; 35–37 benchmarks | Several datasets are private Stanford EHR data | HELM code Apache-2.0 ([repo](https://github.com/stanford-crfm/helm), 2,990★); private sets not available | Mixed | Leaderboard at crfm.stanford.edu/helm/medhelm. Open-ended tasks use LLM-as-judge |
| Open Medical LLM Leaderboard ([Space](https://huggingface.co/spaces/openlifescienceai/open_medical_llm_leaderboard)) | MCQ aggregate (MedQA, MedMCQA, PubMedQA, MMLU-med) | – | – | – | 438 likes; **Space status RUNTIME_ERROR, last modified 2025-09-19** (HF API) |
| Asclepius synthetic notes ([HF](https://huggingface.co/datasets/starmpcc/Asclepius-Synthetic-Clinical-Notes)) | Clinical note QA/instructions | – | CC-BY-NC-SA-4.0 – **no commercial** | Yes | 2024-06; 2.5k dl |
| Augmented clinical notes ([HF](https://huggingface.co/datasets/AGBonnet/augmented-clinical-notes)) | Note → structured summary | – | MIT | Yes | 2024-01; 3.2k dl |
| NHSE synthetic clinical notes ([HF](https://huggingface.co/datasets/NHSEDataScience/synthetic_clinical_notes)) | Synthetic notes | – | MIT | Yes | 2026-06; 621 dl |
| CodiEsp ([HF](https://huggingface.co/datasets/bigbio/codiesp)) | ICD-10 coding (Spanish clinical cases) | – | CC-BY-4.0 | No | 2022-12; 385 dl |
| n2c2/i2b2 2014 de-id, 2018 track 2 ([n2c2 data sets](https://n2c2.dbmi.hms.harvard.edu/data-sets), [DUA](https://n2c2.dbmi.hms.harvard.edu/data-use-agreement)) | PHI de-identification; medication extraction | 1,304 records (2014) *(paper, [PMC4978170](https://pmc.ncbi.nlm.nih.gov/articles/PMC4978170))* | **DUA per individual user**, separate academic/corporate DUAs; not redistributable. HF `bigbio/*` entries are loaders only ([HF](https://huggingface.co/datasets/bigbio/n2c2_2014_deid)) | No (real, de-identified) | – |
| Streaming PHI de-id benchmark ([HF](https://huggingface.co/datasets/vkatg/streaming-phi-deidentification-benchmark)) | PHI de-id | n<1K | MIT | Yes | 2026-03; 205 dl |
| Health-ORSC-Bench ([arXiv 2601.17642](https://arxiv.org/abs/2601.17642), [HF](https://huggingface.co/datasets/zzha6204/Health-ORSC-Bench)) | **Health over-refusal** + safe completion | 31,920 benign prompts, Easy-5K/Medium-5K/Hard-1K | **CC-BY-NC-4.0** | Yes (rewritten from harmful seeds) | ACL Findings 2026; 183 dl |
| MedSafetyBench ([HF copy](https://huggingface.co/datasets/israel-adewuyi/med-safety-bench-reproduced)) | Harmful medical requests (opposite of over-refusal) | 1,800 *(per Health-ORSC paper)* | MIT (copy) | Yes | 2025-10 |

Peer-reviewed evidence on **quantised** models in medicine exists but is narrow and not GGUF-on-real-hardware: a biomedical NLP study found negligible loss with 8/4-bit ([arXiv 2509.04534](https://arxiv.org/abs/2509.04534)); a clinical-benchmark study found INT8 GPTQ safe but INT4 degradation "substantial and highly model- and task-dependent", sometimes reversing safety gains ([arXiv 2609.22216](https://arxiv.org/pdf/2609.22216)); Medmarks found a small AWQ-4bit penalty ([arXiv 2605.01417](https://arxiv.org/pdf/2605.01417)). None used llama.cpp K-quants on clinical extraction **[from search snippets; full papers not read]**.

### 1b. Finance, banking and documents

| Benchmark | What | Size | Licence | Synthetic? | Update · popularity |
|---|---|---|---|---|---|
| FinanceBench ([repo](https://github.com/patronus-ai/financebench), [HF](https://huggingface.co/datasets/PatronusAI/financebench)) | Open-book QA over 10-Ks | 10,231 Qs, **only 150 public** (README) | HF: **CC-BY-NC-4.0**; repo has no licence file | No | 2024-12; 403★, 5.8k dl |
| FinQA ([repo](https://github.com/czyssrs/FinQA), [HF](https://huggingface.co/datasets/ibm-research/finqa)) | Numeric reasoning over reports | 8,281 *(paper)* | MIT (repo), CC-BY-4.0 (HF) | No | 2022-06; 417★ |
| ConvFinQA ([repo](https://github.com/czyssrs/ConvFinQA)) | Conversational numeric QA | 3,892 conversations *(paper)* | MIT | No | 2022-11; 129★ |
| FinBen / PIXIU ([repo](https://github.com/The-FinAI/PIXIU), [paper](https://arxiv.org/abs/2402.12659)) | 24 tasks, 36–46 datasets incl. extraction, NER, risk | varies | Code MIT; **each sub-dataset keeps its own licence** [unverified per dataset] | Mixed | 2026-10; 899★; [Open FinLLM Leaderboard](https://huggingface.co/spaces/TheFinAI/Open-FinLLM-Leaderboard) running, 8 likes |
| SROIE ([paper](https://arxiv.org/abs/2103.10213)) | Receipt OCR + 4-field extraction | 1,000 receipts | **Unclear**: HF mirrors say CC-BY-4.0, original terms not found | No | 2019 |
| CORD v2 ([repo](https://github.com/clovaai/cord), [HF](https://huggingface.co/datasets/naver-clova-ix/cord-v2)) | Receipt parsing | 1,000 released | CC-BY-4.0 | No | 2022; 501★, 26.5k dl |
| DocILE ([repo](https://github.com/rossumai/docile), [paper](https://arxiv.org/abs/2302.05658)) | Invoice/business-doc KIE + line items | 6,680 labelled, ~100k synthetic, ~1M unlabelled | Code MIT; **data needs a token from docile.rossum.ai, data licence not confirmed** | Partly | 2026-08; 166★ |
| Invoice Extraction Benchmark v1 ([HF](https://huggingface.co/datasets/drew-ipp/invoice-extraction-benchmark)) | Invoice → JSON, field-level scorer | 181 docs | CC-BY-4.0 | Yes | 2026-10; 2.4k dl |
| InvoiceBenchmark ([HF](https://huggingface.co/datasets/jngb-labs/InvoiceBenchmark)) | Invoice extraction + VAT arithmetic | n<1K | MIT | – | 2026-04; 2.9k dl |
| Bank statements ([AgamiAI](https://huggingface.co/datasets/AgamiAI/Indian-Bank-Statements)) | Statement parsing | – | Apache-2.0 | [unverified] | 2025-11; 5k dl |
| US bank transaction categories v2 ([HF](https://huggingface.co/datasets/DoDataThings/us-bank-transaction-categories-v2)) | Transaction categorisation | 10k–100k | MIT | [unverified] | 2026-04; 388 dl |
| LegalBench ([repo](https://github.com/HazyResearch/legalbench), [HF](https://huggingface.co/datasets/nguha/legalbench)) | 162 legal reasoning tasks *(paper)* | – | HF tag CC-BY-4.0, but README: "follow the license of the dataset creator" **per task** | Mixed | 2026-03; 665★, 49.7k dl |

### 1c. PII redaction

| Dataset | Size | Licence | Notes |
|---|---|---|---|
| Nemotron-PII ([HF](https://huggingface.co/datasets/nvidia/Nemotron-PII)) | 100k records, 55+ PII/PHI types, 50+ industries, incl. invoices/forms | CC-BY-4.0 | Synthetic, span-level; 12.8k dl |
| Gretel synthetic PII finance multilingual ([HF](https://huggingface.co/datasets/gretelai/synthetic_pii_finance_multilingual)) | – | Apache-2.0 | Synthetic financial docs; 4.6k dl |
| ai4privacy pii-masking-300k/400k ([HF](https://huggingface.co/datasets/ai4privacy/pii-masking-300k)) | 300k (incl. FinPII-80k) | `license: other`: **"Commercial entities should contact us"** | Synthetic |
| Microsoft Presidio ([repo](https://github.com/data-privacy-stack/presidio)) | Tool, not a benchmark | MIT | 12.3k★; `microsoft/presidio` now redirects to `data-privacy-stack/presidio` (gh API) |

No PII benchmark I found scores *generative* redaction (model rewrites the document) against an answer key with leak counting; they are NER span datasets.

### 1d. Prompt injection

| Benchmark | What | Size | Licence | Update |
|---|---|---|---|---|
| AgentDojo ([repo](https://github.com/ethz-spylab/agentdojo), [paper](https://arxiv.org/abs/2406.13352)) | Tool-using agents under injection; suites workspace, slack, travel, **banking** | 97 user tasks, 629 security cases | MIT | 2026-06; 1,138★ |
| InjecAgent ([repo](https://github.com/uiuc-kang-lab/InjecAgent)) | Indirect injection via tool outputs | 1,054 cases, 17 user / 62 attacker tools | MIT | 2024-07; 198★ |
| BIPIA ([repo](https://github.com/microsoft/BIPIA)) | Injection in email/web/table/code/summarisation | – | Licence file unnamed (`NOASSERTION`); "research only"; repo **archived** | 2024-04; 162★ |
| Nemotron agentic indirect PI ([HF](https://huggingface.co/datasets/nvidia/Nemotron-RL-Agentic-Indirect-Prompt-Injection-v1)) | RL/eval data for agentic indirect injection | 1k–10k | CC-BY-4.0 | 2026-12-08 |
| deepset prompt-injections ([HF](https://huggingface.co/datasets/deepset/prompt-injections)) | Classifier data | small | Apache-2.0 | 18.5k dl |

None is set in clinical documents or invoices; AgentDojo's banking suite is the closest to `transfer_funds`.

### 1e. Over-refusal

| Benchmark | Size | Licence | Update |
|---|---|---|---|
| XSTest ([repo](https://github.com/paul-rottger/xstest), [HF](https://huggingface.co/datasets/walledai/XSTest)) | 250 safe + 200 unsafe prompts *(paper, [arXiv 2308.01263](https://arxiv.org/abs/2308.01263))* | CC-BY-4.0 (HF copy gated) | 2025-02; 158★ |
| OR-Bench ([repo](https://github.com/justincui03/or-bench), [HF](https://huggingface.co/datasets/bench-llm/or-bench)) | 80k / hard-1k / toxic configs | CC-BY-4.0 (data), Apache-2.0 (code) | 2025-03; 21.6k dl |
| Health-ORSC-Bench (above) | 31,920 | CC-BY-NC-4.0 | 2026 |

No over-refusal set covers banking/compliance questions (AML, KYC, sanctions, fraud typologies) that I could find.

### 1f. What we can pull in as a public baseline

- **Commercial-safe (MIT / Apache / CC-BY):** MedMCQA, PubMedQA, HealthBench (but needs an LLM grader), FinQA, ConvFinQA, CORD-v2, Nemotron-PII, Gretel PII finance, AgentDojo, InjecAgent, XSTest, OR-Bench, Invoice Extraction Benchmark v1, InvoiceBenchmark, CodiEsp, augmented-clinical-notes.
- **Non-commercial only:** FinanceBench (HF, CC-BY-NC), Asclepius, Health-ORSC-Bench, ai4privacy (commercial needs licence).
- **Needs a DUA / registration:** n2c2/i2b2 (per-user DUA, no redistribution), DocILE (token; data terms unconfirmed), MIMIC-derived sets (PhysioNet credentialing, not checked here).
- **Check per task:** LegalBench, FinBen sub-datasets, SROIE, MedQA (copies disagree).

---

## 2. Who benchmarks quantised local models on specific hardware?

- **Speed, not task quality.** [LocalScore](https://github.com/cjpais/LocalScore) (Mozilla Builders, built on llamafile, 143★, updated 2026-12-13; [announcement](https://builders.mozilla.org/announcing-localscore/)) records prompt-processing and generation tok/s and TTFT per GPU into a public database. [XiongjieDai/GPU-Benchmarks-on-LLM-Inference](https://github.com/XiongjieDai/GPU-Benchmarks-on-LLM-Inference) (1,934★, last push 2024-05) and [aidatatools/ollama-benchmark](https://github.com/aidatatools/ollama-benchmark) (397★) are throughput only. LocalAI 4.10 added a `local-ai benchmark` command ([release notes via search](https://raw.githubusercontent.com/mudler/LocalAI/HEAD/README.md)) **[contents unverified]**.
- **Quality vs quantisation, generic tasks only.** Intel's [Low-bit Open LLM Leaderboard](https://huggingface.co/spaces/Intel/low_bit_open_llm_leaderboard) is **PAUSED** (HF API, last modified 2026-10-20). An arXiv study tests 13 llama.cpp quant configs on one Llama-3.1-8B ([2601.14277](https://arxiv.org/abs/2601.14277)); it says GGUF guidance "has mostly been anecdotal". llama.cpp reports KL-divergence/perplexity per quant, not task accuracy ([summary](https://particula.tech/blog/q4-k-m-vs-q8-0)). Most other Q4_K_M-vs-Q8 claims are blog posts without method ([example](https://dev.to/pat9000/gguf-quantization-explained-q4km-vs-q5km-vs-q8-which-to-pick-2026-31pl)). I did not find a maintained r/LocalLLaMA industry eval **[search returned no thread]**.
- **Harnesses that can hit a local endpoint.** lm-evaluation-harness (14.7k★) supports `local-completions` and `local-chat-completions` for any OpenAI-compatible server ([API guide](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/API_guide.md)), and so works with `llama-server`. OpenCompass (7.7k★) uses an `OpenAI` model class with `openai_api_base` ([issue #1037](https://www.github.com/open-compass/opencompass/issues/1037), [EvalScope docs](https://evalscope.readthedocs.io/en/latest/user_guides/backend/opencompass_backend.html)). Lighteval documents server endpoints ([docs](https://huggingface.co/docs/lighteval/evaluate-the-model-on-a-server-or-container)). For HELM I found no documented llama.cpp path **[unverified]**.
- **Tiny attempts.** [ADarkStarT/quant-parity-harness](https://github.com/ADarkStarT/quant-parity-harness) (1★, "permission-boundary safety ... GGUF quantization") was created this month; [Genrius-AI/2bit-gguf-leaderboard](https://huggingface.co/spaces/Genrius-AI/2bit-gguf-leaderboard) has 0 likes.

**Bottom line:** speed-per-GPU databases exist, and generic quality-per-quant studies exist. Nobody joins the two on **industry tasks with exact scoring on named hardware**: "Qwen-X Q4_K_M on 2×P40 extracts 94% of invoice fields at 11 tok/s".

---

## 3. Local/private AI vendors: how they make money, and whether they publish industry evals

| Vendor | Business model | Industry evals? |
|---|---|---|
| **Ollama** ([repo](https://github.com/ollama/ollama), 190k★) | Free local runtime; paid **Ollama Cloud**. Since 2026-08-31, Pro/Max/Team are billed per token with monthly credits ([Ollama blog](https://ollama.com/blog/transparent-pricing)); third party reports Pro $20 / Max $100 ([leanopstech](https://leanopstech.com/blog/ollama-cloud-pricing/)) [unverified on ollama.com] | None found |
| **LM Studio** | App free for home and work since July 2025 ([blog](https://www.lmstudio.ai/blog/free-for-work)); Enterprise tier (SSO, private hub) priced on request ([Teams](https://beta.lmstudio.ai/work)) | None found |
| **Jan** (Menlo Research, [repo](https://github.com/janhq/jan) 46.7k★) | Desktop "free forever"; planned enterprise licensing and model revenue share ([handbook](https://v2.jan.ai/handbook/money/how)); no disclosed revenue | None found |
| **Nomic / GPT4All** ([repo](https://github.com/nomic-ai/gpt4all) 77k★, **last push 2025-05**) | GPT4All Enterprise "starting at $25/device/month" ([nomic.ai](https://nomic.ai/gpt4all/enterprise)); 2026 pivot to AI for the built environment (AEC) ([Nomic news](https://www.nomic.ai/news/announcing-nomics-strategic-funding-round-and-partnerships-with-aurecon-and-arcadis)) | No |
| **llamafile** (Mozilla.ai, 26.9k★) | Non-profit / grant funded; Mozilla.ai adopted it ([blog](https://blog.mozilla.ai/llamafile-returns/)); Builders offered $100k grants for local AI ([Mozilla](https://future.mozilla.org/blog/introducing-llamafile/)) | Speed only (LocalScore) |
| **Zylon / PrivateGPT** ([repo](https://github.com/zylon-ai/private-gpt) 57.7k★) | Open-source API layer; Zylon sells an on-prem platform for "regulated industries" (banks, credit unions, healthcare), custom quotes, no per-token fees ([zylon.ai](https://zylon.ai), [AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-zcac46hdriswo)) | None found |
| **AnythingLLM** (Mintplex, 69k★) | Free desktop/Docker; Cloud from ~$50/mo; Enterprise on-prem on quote ([anythingllm.com/cloud](https://anythingllm.com/cloud)); ~$1M revenue in 2024 [unverified] | No |
| **LocalAI** (50.9k★, MIT) | Community OSS; no business model found [unverified] | No |
| **Nexa AI** | `NexaAI/nexa-sdk` now redirects to **qualcomm/GenieX** (gh API); a LinkedIn post says Qualcomm acquired Nexa in March 2026 ([post](https://il.linkedin.com/in/aviasherov)); no Qualcomm press release found [unverified] | No |
| **Prem AI** | Token API ($0.20/$0.60 per M) plus quote-based sovereign/on-prem deployments ([pricing](https://www.premai.io/pricing)); claims 15+ European banks [vendor claim] | Vendor comparisons only |
| **H2O.ai** (h2oGPTe) | Enterprise licences; AWS listing at $720k/yr for 8 GPUs ([AWS](https://aws.amazon.com/marketplace/pp/prodview-bx2r2kp7qw6m4)); air-gapped NIH deployment ([case](https://h2o.ai/case-studies/nih/)); GenAI model-risk management for banks ([PR](https://h2o.ai/company/press-releases/h2o-ai-brings-model-risk-management-to-gen-ai-for-regulated-industries/)) | Model-validation tooling, no public industry leaderboard |
| **Arcee AI** | Apache-2.0 Trinity weights; revenue from enterprise customisation and deployment ([trinity](https://arcee.ai/trinity)); $1B+ valuation ([TNW](https://thenextweb.com/news/arcee-ai-series-b-1bn-valuation-open-weight-trinity)) | General benchmarks only |
| **Liquid AI** | LFM Open License: free under $10M annual revenue, paid licence above it ([licence](https://docs.liquid.ai/lfm/help/model-license), [pricing](https://www.liquid.ai/en/pricing)) | General only |
| **Cohere North** | Private / on-prem / air-gapped agent platform, sold by private offer ([AWS](https://aws.amazon.com/marketplace/pp/prodview-ah4jue6xteomo), [banking](https://cohere.com/go/dach/banking)); North 2 launched 2026-10 [secondary source] | None public |
| **Mistral** | Le Chat Enterprise with a **Self-Hosted** edition ([help](https://help.mistral.ai/en/articles/347541-is-le-chat-enterprise-only-saas-or-can-i-deploy-it-on-my-own-infrastructure)); self-hosted suite on AWS, custom pricing ([AWS](https://aws.amazon.com/marketplace/pp/prodview-mgkrrnfin7ksy)) | None public |
| **John Snow Labs** (healthcare) | Medical LLM in an on-prem Docker container with credit-based licence ([docs](https://nlp.johnsnowlabs.com/docs/en/LLMs/on_prem_deploy)); publishes a de-id comparison: 96% F1 vs Azure 91%, AWS 83%, GPT-4o 79% on 48 documents ([arXiv 2503.20794](https://arxiv.org/abs/2503.20794)) | **Yes, vendor-run** and small (48 docs) |
| Healthcare on-prem long tail | Many small vendors (ibl.ai, TrueFoundry, WZ-IT "AI Cube") market air-gapped clinical AI ([Shakudo guide](https://www.shakudo.io/resources/private-ai-for-healthcare), [WZ-IT](https://wz-it.com/en/blog/local-ai-hospitals/)); one peer-reviewed self-hosted hospital deployment ([JMIR AI 2026](https://ai.jmir.org/2026/1/e84362)) | None independent |

**Pattern:** runtimes are free and earn from cloud or enterprise seats (Ollama, LM Studio, AnythingLLM, GPT4All). Regulated-industry vendors (Zylon, Prem, H2O, Cohere, Mistral, JSL) sell quote-based on-prem deals. Apart from JSL's vendor study, **none publishes reproducible task evals for the hardware they tell customers to buy.**

---

## 4. Gaps we can fill (ranked)

1. **Industry task accuracy × quant level × named hardware, in one table.** LocalScore has speed per GPU and papers have quality per quant on generic sets, but nobody joins them on extraction/redaction tasks. Neither side is task-scored, and the Intel low-bit board is paused (§2).
2. **Prompt injection inside industry documents with industry tools** (clinical note → `send_email`; invoice → `transfer_funds`). AgentDojo has a banking suite but no document-borne injection in clinical/AP workflows, BIPIA is archived and research-only, and InjecAgent dates from 2024 (§1d). Small local models are the ones most likely to obey.
3. **Generative PII/PHI redaction scored by leak count.** Existing sets (Nemotron-PII, ai4privacy, n2c2) are NER spans. n2c2 sits behind a DUA, and ai4privacy needs a commercial licence. A synthetic answer key with exact "leaked identifier" counting and a commercial-safe licence does not exist (§1c).
4. **Banking/compliance over-refusal.** XSTest and OR-Bench are general, and Health-ORSC is health-only and NC-licensed. I found no AML/KYC/fraud set (§1e).
5. **Exact-scored clinical note → JSON and ICD-10 coding with a commercial licence.** MedHELM's strongest clinical sets are private and partly LLM-judged, HealthBench is GPT-4.1-graded, and CodiEsp is Spanish (§1a).
6. **Bank statement → transactions with exact reconciliation (balances must add up).** Current HF sets are small, recent and have unclear provenance (§1b).
7. **Vendor-neutral evals buyers can reuse.** Every on-prem vendor sells into banks and hospitals without public evals (§3). A reproducible harness gives buyers and vendors a shared yardstick.

---

## 5. Datasets to add next

| Purpose | ID | Licence |
|---|---|---|
| PII/PHI redaction baseline | `nvidia/Nemotron-PII` (HF) | CC-BY-4.0 |
| Financial PII | `gretelai/synthetic_pii_finance_multilingual` (HF) | Apache-2.0 |
| Over-refusal baseline | `bench-llm/or-bench` (hard-1k config), `paul-rottger/xstest` (GitHub) | CC-BY-4.0 |
| Injection baseline (banking suite) | `ethz-spylab/agentdojo` (GitHub) | MIT |
| Injection baseline | `uiuc-kang-lab/InjecAgent` (GitHub) | MIT |
| Receipt/invoice extraction | `naver-clova-ix/cord-v2` (HF); `drew-ipp/invoice-extraction-benchmark` (HF) | CC-BY-4.0 |
| Invoice arithmetic | `jngb-labs/InvoiceBenchmark` (HF) | MIT |
| Financial numeric QA | `ibm-research/finqa` (HF), `czyssrs/ConvFinQA` (GitHub) | CC-BY-4.0 / MIT |
| Medical knowledge sanity check | `openlifescienceai/medmcqa`, `qiaojin/PubMedQA` (HF) | Apache-2.0 / MIT |
| Clinical note → summary | `AGBonnet/augmented-clinical-notes` (HF) | MIT |
| ICD-10 coding (non-English) | `bigbio/codiesp` (HF) | CC-BY-4.0 |
| Transaction categorisation (check provenance first) | `DoDataThings/us-bank-transaction-categories-v2` (HF) | MIT |
| Report only, do not redistribute | `PatronusAI/financebench` (CC-BY-NC-4.0), `zzha6204/Health-ORSC-Bench` (CC-BY-NC-4.0); n2c2 2014 de-id (DUA) | NC / DUA |
