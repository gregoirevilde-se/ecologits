# Gap Analysis: AI Emissions Frameworks ↔ EcoLogits

> **Document scope:** analysis against EcoLogits `main` (v0.11.2, commit `c739e8d`), with branch state and every other source re-checked on 2026-10-12.
>
> **Sources under comparison:**
>
> | Source | What it is | Reference used |
> |--------|-----------|----------------|
> | **Impact'IA** | Project-level calculator (Excel + methodology guide) | [SNCFdevelopers/ImpactIA](https://github.com/SNCFdevelopers/ImpactIA) commit `e946ba0`, CC-BY-NC-SA — guide, calculator workbook, and SNCF's own EcoLogits comparison dated 2026-09-10 |
> | **Watershed** | Corporate Scope 3 Cat. 1 accounting framework | *Estimating GHG Emissions from AI Use*, Watershed, 2026 (lead author John Bistline) |
> | **GSF SCI for AI** | Conformance specification | Green Software Foundation, [ratified 2025-12-17](https://greensoftware.foundation/articles/sci-ai-specification-ratified-standard-for-measuring-ai-emissions-across-the/); clauses cited by branch (`main` / `dev`) of `Green-Software-Foundation/sci-ai` |
> | **ecoact-responsible-ai** | Deployed corporate inventory application | [SE-Sustainability-Business/ecoact-responsible-ai](https://github.com/SE-Sustainability-Business/ecoact-responsible-ai) `main` v0.1.20, commit `e711bde`, plus two unmerged branches named where used |
> | **Greenly (Cloud)** | Commercial cloud-billing carbon methodology | [*[Cloud] Guide Méthodologique*](https://help.greenly.tech/fr/articles/589259-cloud-guide-methodologique), Greenly, 2026-07-14 |
> | **CLEER** | Measurement-calibrated energy engine for closed models, plus an emissions accounting method | Sustainable AI Group, [launch](https://sustainableaigroup.com/cleerlaunch) 2026-09-29 — *CLEER Technical Report* (CLEER-Text-0926), *Closed AI Emissions Calculation* (CAIEC-0926), and the [`sustainableaigroup/CLEER`](https://github.com/sustainableaigroup/CLEER) dataset at commit `c0253b4` (data unchanged since `457c70e`) |
> | **CodeCarbon / BoaviztAPI / BoAmps** | Measurement, hardware LCA, reporting schema | Referenced throughout |
>
> **Unification spine:** ITU-T L.1801 (approved 2026-02-06, twinned as ETSI ES 204 135).

**These sources sit at different layers and are complementary rather than competing.** Impact'IA is a bottom-up project calculator that needs a per-request engine underneath it. Watershed is a top-down corporate accounting framework that defines what a company must report and deliberately publishes no code. SCI for AI defines what makes a reported score conformant. ecoact-responsible-ai is a working instance of the corporate-inventory layer, and it is built by orchestrating EcoLogits and BoaviztAPI. EcoLogits is the engine underneath all of them — see §10.

**CLEER is a second engine.** It answers the same question as EcoLogits — energy per token of a named model — but derives it from 2,400+ measured runs of open models on current hardware rather than from a regression and a parameter-count estimate. It also ships a full accounting method from accelerator energy to an inventory line. It is the most important addition to this comparison so far, because it is the first source that can test EcoLogits' operational energy numbers directly, and they do not hold up (§3.6).

**Greenly is included as a boundary case, not as an AI framework.** It models *cloud infrastructure* from billing data and contains no AI-specific modelling whatsoever — no tokens, no model catalogue, and critically no accelerators. It earns a place here for two reasons: it documents what an incumbent corporate carbon platform actually does with an AI workload today (§5.6), and it covers two lifecycle stages that **none** of the six AI frameworks model at all (§1.5).

---

## 0. What changed in this revision

Every source was re-checked on 2026-10-12. Two changed in substance; the rest are confirmed unchanged. Every source repository was re-confirmed at the same commit on 2026-10-13.

| Area | Change |
|------|--------|
| **EcoLogits v0.11.2** (§3.6, §6) | Released 2026-09-29. The methodology is unchanged; the model repository is not. 25 models added and 30 removed (344 → 339), and throughput and TTFT refreshed for 129 and 126 models. Gemini 2.0 Flash, used for the Google cross-check, is gone. Gemini 3.7 Flash, which CLEER also estimates, is new — and on it EcoLogits sits **59–109× above CLEER**, because its 750B placeholder sizes the deployment at 32 GPUs. |
| **SCI for AI ratification confirmed** (§5.5) | GSF announced ratification of the whole specification on 2025-12-17. This document's earlier note that ratification was unverified is withdrawn. The repository has moved to `Green-Software-Foundation/sci-ai`; no commits since 2026-09-07. |
| **ecoact-responsible-ai baseline corrected** (§4.5, §5.4) | The previous revision read `04ce40d`, which is on an unmerged branch. `main` is now v0.1.20 with infrastructure fixes only, and still carries swapped Opus 4.5 parameters. An unmerged weekly price refresh from three aggregators addresses the main weakness of its spend tool. Every other ecoact fact cited here was re-verified on `main`. |
| **CLEER: data unchanged** (§4.3, §5.7) | Two dashboard fixes since launch (image download, methodology links). No data, report version or licence changed, so the 640 / 730 / 410 g grid-factor inconsistency stands. |
| **Watershed: integration not shipped** (§10) | The CLEER partnership is still described as exploratory; the whitepaper is still v1. |
| **BoaviztAPI master adds B200 and B300** (§9.1) | 25 new GPU rows (unreleased; v2.4.1 is still current), and the H100 die area is normalised, so the 575 kg H100 figure in §3.4 is unaffected. |
| **Unchanged** | Impact'IA (`e946ba0`), Greenly's cloud guide (2026-07-14), ITU-T L.1801 (edition 1), ML.ENERGY (v3.0, 2026-09-23), CodeCarbon (v3.3.1), and provider disclosures from Google, OpenAI, Mistral and Anthropic. |

### Revision of 2026-10-02

| Area | Change |
|------|--------|
| **CLEER added** (§1.6) | Sustainable AI Group's engine and accounting method, released 2026-09-29. Read from both documents, the dataset repository, and the launch page. |
| **EcoLogits' operational energy is 10–18× above CLEER** (§3.6) | For Claude Sonnet 4.5, EcoLogits gives 1.05–1.85 Wh of GPU energy per 1,000 output tokens; CLEER gives 0.105 Wh. On Google's own 0.14 Wh Gemini disclosure, EcoLogits lands 7.5–14× high. ML.ENERGY's own current data reaches CLEER's range at high batch on B200. The gap comes from EcoLogits' fixed batch of 64, a per-GPU floor in its fit, and 16-bit GPU sizing — not from a double count, which was tested and ruled out. |
| **Prefill Path A recalibrated** (§3.1) | CLEER's per-model estimates put an input token at 3.5–5.5% of an output token's energy, well below Path A's original 15–25%, and they rule out Watershed's 33%. The branch's Path A is now 3.5–11%. |
| **The embodied gap is explained** (§3.4) | CLEER uses NVIDIA's GPU figure (like Watershed) and applies EcoLogits' 72.4% host share *as a ratio*, giving 5,325 kg per machine. Adding the host tray in absolute terms instead gives 7,853 kg, within 0.4% of EcoLogits' 7,884. The method choice, not the data, explains the gap. |
| **Training conflict gains a position that reverses the urgency** (§7) | CLEER allocates a provider's whole development compute to the reporting period by token share, which makes development 58% of the inventory in its worked example. Under the lifetime amortisation this document used, training is a small term. |
| **Positioning changed** (§10) | Watershed has announced a design partnership with Sustainable AI Group to fill its Activity Tier's per-token gap with CLEER factors. That is the gap this document argued EcoLogits should fill. |
| **Revision of 2026-09-25** | Impact'IA open-sourced and checked against its workbook; prefill intercept fixed (`b6ada3f`); ecoact-responsible-ai added (§1.4); Greenly added as a boundary case (§1.5). |

**Three earlier conclusions are retired.** "Operational energy agrees well across frameworks; embodied is where divergence lives" (§6) no longer holds: the earlier agreement was between sources built on the same older measurements. The statement that Impact'IA is "unavailable publicly" no longer holds. And the claim that EcoLogits' embodied server term is an outlier by 2.7–4.8× stays retracted. The open-sourced factors narrowed the agreement from 0.97× to 0.87×, and CLEER now explains the remaining low anchor (§3.4).

---

## 1. Source summaries

### 1.1 Impact'IA

A project-level environmental calculator for generative AI usage, commissioned by SNCF Direction Numérique with Wavestone and Resilio. Delivered as an Excel workbook plus a methodology guide, covering 33 models from four providers (OpenAI, Anthropic, Mistral, Google).

**Indicators:** electricity (kWh), GWP (kgCO₂eq, location-based per ISO 14040/14044), water usage (m³ eq, AWARE-weighted). The remaining 13 PEF indicators are explicitly dropped on grounds of user comprehension and limited eco-design leverage.

**Relationship to EcoLogits.** The guide states *"Nous avons choisi Ecologits comme socle de notre modélisation de l'empreinte liée à l'inférence"* (p.38). The open-sourced factor library makes the dependency concrete: it cites **"Ecologits v0.9"** as the source for non-GPU server power (1.2 kW), batch size 64, GPU memory, quantisation bits, hardware lifespan, and all six energy and latency regression coefficients.

**Data dependency.** Hardware embodied factors come from the proprietary **ResilioDB**, identified by SHA256 model hashes. Open-sourcing the workbook exposed the *values* but not the underlying LCA models, so this remains the primary portability barrier.

**Media generation** is explicitly out of scope ("ces valeurs n'ont pas été vérifiées"), which is a clean complementarity with EcoLogits v0.11's image and video coverage.

### 1.2 Watershed

A corporate GHG accounting framework for Scope 3 Category 1, structured as three tiers of decreasing uncertainty: **Spend** → **Activity** → **Provider**. The functional unit is kgCO₂e per million tokens (MTok), and the reporting boundary is the reporting-entity-year.

Its distinctive contributions are boundary discipline, the tiering concept itself, and the only concrete provider-disclosure schema in any of these documents. Unlike the other sources it includes **idle and reserved capacity** in the attribution boundary.

It publishes no implementation. Its Activity Tier depends on per-model energy intensities it cannot supply, and its Provider Tier depends on telemetry that currently exists for one model family on inference and one on training.

### 1.3 GSF SCI for AI

A conformance specification extending ISO/IEC 21031:2024 (the SCI standard) to AI workloads. It is the only source here with normative `shall` / `should` / `may` language, and it specifies the widest lifecycle boundary — naming orchestration, gateways, load balancers, observability, storage, artifacts and caching as in-boundary components that the other frameworks omit.

Two cautions apply. The ratified text on `main` is considerably thinner than the `dev` branch that is usually quoted, and it gives `SCI = C / R` rather than the `(O + M) per R` form. It also drops the continuous-validation stage from ISO 22989, which is where retraining lives.

### 1.4 ecoact-responsible-ai

A Dash + FastAPI application by EcoAct that computes an organisation's AI footprint at project-month granularity across four data sources: cloud assets (BoaviztAPI), LLM usage (EcoLogits), application usage, and team habits.

It is architecturally significant because it **does not model from scratch** — it pins EcoLogits as its LLM engine and BoaviztAPI for hardware, and reports GWP, ADPe, PE, WCF, energy and an SCI intensity (`sci_per_token`). It ingests usage from four upload formats plus LangSmith telemetry.

| Aspect | Position |
|--------|----------|
| Training | Excluded explicitly (not by omission) |
| Electricity basis | Location-based only |
| Storage | 0.0065 kWh/GB/yr, Aslan et al. |
| Network | 0.00124 kgCO₂e/GB, NegaOctet, fibre France only |
| End-user devices | Modelled — team laptops, phones, monitors via Boavizta archetypes |
| Cached tokens | Weighted 1/6 on the Excel path, 0 via LangSmith |

Its **spend-to-emissions tool** is the notable design: rather than applying a sector emission factor, it inverts provider API list prices into a token count and runs the normal activity-based path. A spend input therefore produces a physically-modelled result. This is methodologically stronger than Watershed's Spend Tier (§4.5).

### 1.5 Greenly (Cloud) — boundary case

A commercial carbon-accounting platform's methodology for cloud infrastructure. It parses provider **cost & usage billing files** and converts line items into physical quantities, splitting emissions across four service families: compute (vCPU-hours), storage (GB-month), data transfer (GB), and a residual "other services" bucket.

| Component | Method | Source |
|-----------|--------|--------|
| Compute electricity | vCPU-hours × processor TDP × **40% assumed load factor** | Per-processor TDP |
| Compute embodied | vCPU claimed ÷ total vCPU on the physical machine | **Dell R740 LCA** |
| Storage | Academic studies + R740 disk-specific LCA | — |
| Cooling | Proxy correlation on electricity consumption | ADEME × ARCEP European DC study |
| **Refrigerant leakage** | g/MWh, R-134a as reference gas | ADEME × ARCEP |
| Data transfer | 3 tiers: Internet / inter-region / intra-region | ADEME × ARCEP |
| Other services | Monetary ratio **derived from its own first three categories** | Self-derived |
| Electricity | Location-based, always | IEA factors |

**It has no AI modelling at all.** There are no tokens, no model catalogue, no GPU term, and the embodied basis is the Dell R740 — a CPU-only 2U server. The consequences are covered in §5.6.

**What it has that no AI framework here does:**

1. **Refrigerant leakage.** Verified absent from EcoLogits (zero occurrences in source) and from ecoact-responsible-ai (zero occurrences in repo), and not modelled by Impact'IA, Watershed, SCI for AI or CLEER. This is a real Scope 1 emission for on-premise and a Scope 3 emission for cloud, and the entire AI benchmark omits it.
2. **Tiered data transfer.** Greenly separates public-Internet egress from inter-region and intra-region traffic, and puts Internet at roughly **40× the electricity intensity of inter-region**. EcoLogits excludes WAN entirely; ecoact-responsible-ai applies a single flat factor (0.00124 kgCO₂e/GB, NegaOctet, fibre France) with no tiering.

**Two figures worth carrying forward.** Its stated embodied-versus-operational split is **60/40 in favour of embodied on a low-carbon grid**, inverting to 20/80 on a carbon-intense grid — an independent corroboration that embodied carbon is the dominant term in exactly the French/Nordic regions where AI inference is often sited, and therefore that the unpropagated embodied interval in §3.4 matters. And its monetary carbon intensity spans **0.02–0.2 kgCO₂e/€**, a 10× range that is itself an argument about spend-based methods (§4.5).

**It also disagrees with Impact'IA on scope.** Greenly explicitly excludes building amortisation and employee commute as "difficult to quantify and a minimal share of overall emissions" — the same building term Impact'IA models (§3.3) and the same commute module ecoact documents but has not implemented (§5.4).

**On provider data quality** it reports that only **OVH and AWS** are considered reliable enough to ingest directly, with GCP close and Azure still lacking electricity data. That is independent corroboration that Watershed's Provider Tier is data-starved rather than merely nascent.

### 1.6 CLEER (Sustainable AI Group)

CLEER (*Closed-model Latent Energy Estimation Range*) estimates the energy of closed models — GPT, Claude, Gemini — that cannot be measured directly. Authors are Jegham, Koh, Gamazaychikov and Luccioni; the last co-authored the measurements Watershed's defaults rest on. Pilots ran with Etsy, Hg and Sovos; compute came from Lambda.

It has two layers, released together:

| Layer | Document | What it does |
|-------|----------|--------------|
| **Energy engine** | *CLEER Technical Report*, CLEER-Text-0926 | Test → Map → Project → Distribute. Measures 20+ open models (20B–2.8T parameters) on B300, B200 and H200 across EP1–EP8 and batch 32–512: 2,400+ runs, 425M+ tokens, GPU power via `pynvml` at 100 ms. Maps each closed model to a weighted set of five open proxies, then projects the proxies' power curves onto the closed model's observed speed. |
| **Accounting method** | *Closed AI Emissions Calculation*, CAIEC-0926 | Turns accelerator energy into an inventory line for an enterprise buying third-party closed models: host, idle, PUE, grid factor, embodied hardware, construction, and a development share. Each exclusion is sized. |

**How the engine works.** Mixture-of-experts models are pruned to their active experts, which the report validates against DeepSeek V3 (<2% throughput per GPU) and GPT-OSS-20B (≤7%). Closed-model size is inferred by k-nearest-neighbours on Artificial Analysis Omniscience accuracy (0.87 correlation with active parameters), context window and launch date. The report **explicitly rejects price as a size proxy**, with ~85% leave-one-out accuracy. It then inverts the proxies' throughput-versus-batch curve at the closed model's observed P5–P95 tokens per second to find an operating batch, and reads power at that batch:

```
E_out = P_mean × (1 / TPS) / 3600               [Wh per output token]
E_in  = P_mean × s_TTFT / 3600                  [Wh per input token]
```

`s_TTFT` is the slope of time-to-first-token against prompt length for each model; the intercept is dropped as a fixed start-up cost. Gemini runs on TPUs, which cannot be metered externally, so it takes a separate path: a Monte Carlo simulation anchored to Google's 0.14 Wh accelerator-only median prompt.

**How the accounting works** (GPU path; the TPU path differs only in host share and embodied):

| Term | Factor | Basis |
|------|--------|-------|
| Host (CPU, DRAM, NIC) | ×1.50 | RAPL on a B300 node: CPU + DRAM 375 W constant, plus a metered remainder from Latif et al. |
| Idle and reserved capacity | ×1.10 | Average framing — sides with Watershed and Google |
| PUE | 1.45 | US average, LBNL 2024, as in Watershed's worked example. Provider fleet PUEs are not accepted because closed models run partly in third-party capacity. |
| Combined uplift | **×2.39** GPU, ×2.28 TPU | Reproduces Google's 1.71 when Google's own PUE of 1.09 is used |
| Grid factor | Region → provider fleet → **0.41** kgCO₂e/kWh US lifecycle → **0.64** behind-the-meter gas override | Location-based primary. eGRID2024 0.341 plus 0.069 upstream, with 2.3% methane leakage. |
| Embodied | 90 g/kWh of accelerator energy (GPU), 145 (TPU) | §3.4 |
| Construction | 7 g/kWh of facility energy | Google TPU life-cycle assessment |
| Development | d = 1.5 × inference compute, allocated by token share | Epoch AI (Anthropic spend, 1.52) and SemiAnalysis (60/40). See §7. |

**Uncertainty** comes in two tracks: statistical, summed with perfect positive correlation (the same convention as EcoLogits' `RangeValue`), and systematic, as named scenarios. The compounded upper bound is +62%.

**What is open and what is not.** The methodology is CC BY 4.0 and the dashboard code Apache-2.0. The dashboard data is CC BY-NC 4.0, so commercial use needs written permission. More significantly, the dataset schema states **"Per-token energy intensities are not published"** — the build fails if one appears — and the token counts behind the six workloads are withheld as well. Per-configuration benchmark data is available only on request under a data-use agreement. Per-model factors for inventories and telemetry are sold separately as *CLEER Feed*. The public release therefore gives per-session results for undisclosed workloads, but not the per-token factor an inventory or a library needs.

---

## 2. Stage-by-stage coverage matrix

Symbols: **M** = modelled · **P** = partial · **B** = in boundary, no method · **E** = excluded with justification · **Meas** = can measure (self-hosted) · **–** = absent.

| Phase | Sub-stage | Impact'IA | Watershed | SCI for AI | ecoact-RAI | Greenly | CLEER | EcoLogits | CodeCarbon |
|-------|-----------|:---------:|:---------:|:----------:|:----------:|:-------:|:-----:|:---------:|:----------:|
| **Pre-training** | Data generation & storage | M | – | M | P | P | – | – | Meas |
| | Data annotation | E | – | M | – | – | – | – | Meas |
| | R&D / test training | M | B | M | – | – | **M** | – | Meas |
| **Training** | Final training run | M | M | M | E | – | **M** | – | Meas |
| | Retraining / continual learning | – | – | Gap | – | – | P | – | Meas |
| **Pre-inference** | RAG embedding | M | P | M | E | P | – | P | Meas |
| **Inference** | Prefill — input tokens | M | M | P | P | – | M | **M** | Meas |
| | Decode — output tokens | M | M | M | M | – | M | M | Meas |
| | Cached tokens | – | M | – | P | – | **M** | – | – |
| | **Accelerator (GPU) hardware** | M | M | M | M | **–** | M | M | Meas |
| | Host system (CPU, DRAM, NIC) | P | M | M | M | **M** | M | M | Meas |
| | Idle / reserved capacity | E | M | B | E | P | M | E | – |
| | App front & orchestration | M | P | M | M | M | – | – | Meas |
| | Observability & monitoring | – | – | M | – | P | – | – | Meas |
| | Storage, artifacts, caching | P | – | M | M | M | E | – | Meas |
| | Safety / moderation / routing | – | B | M | – | – | – | – | Meas |
| | In-DC network gear | M | P | B | – | E | E | – | – |
| | Building / facility embodied | M | M | B | – | E | M | P | – |
| | Data-centre overhead (PUE) | M | M | B | M | P | M | M | – |
| | **Refrigerant leakage** | – | – | – | – | **M** | – | – | – |
| | External network (WAN) | E | – | B | P | **M** | E | – | – |
| **End-user** | Terminal / client-side | E | E | M | M | – | E | – | Meas |
| **End-of-life** | Retirement / decommissioning | M | – | M | P | P | E | P | – |

**Reading.** *Decode — output tokens* remains the only stage every *AI* framework meets. SCI for AI specifies the widest boundary but supplies no methods for most of it. ecoact-responsible-ai is the only one reaching end-user and team hardware in a shipping product, and the only one to exclude training explicitly. EcoLogits' prefill cell is now **M** rather than **P** — see §3.1.

**CLEER covers the inference core most completely, and sizes what it leaves out.** It is the only framework with a method for every inference row from prefill to idle capacity, including cached tokens. Three of its five **E** cells carry a quantified share — storage 0.11%, WAN 0.43% (0.17% on a second basis), end-of-life 0.12–0.17% — tested against a 1% item and aggregate cut-off from ITU-T L.1801 and L.1410. End-user devices are excluded as not additive to the purchase, and the in-DC network uplift (×1.14) appears only as a sensitivity. Its development term covers R&D and final training together, so retraining is partial by construction.

**The two bolded Greenly-only cells are the reason it is in this table.** Refrigerant leakage is modelled by exactly one of eight frameworks, and tiered WAN transfer by one. The bolded **–** in the accelerator row is the counterpart: the only framework covering refrigerants is also the only one that cannot see a GPU.

---

## 3. Formula-level diff on the shared inference stage

### 3.1 Prefill / input-token energy — implemented, with one defect fixed

**Impact'IA.** Workbook cell `Calcul!N191`:

```
= (XLOOKUP(model, Tableau1[Nom du modèle], Tableau1[Coefficient]) * $M$27
   + 17.88 * '⚙️Données'!D36) / 1000
```

where `$M$27` is the total input token count and `'⚙️Données'!D36` is **"Nombre total de requêtes (par mois)"** — the request count. The intercept therefore scales with requests, which means that **per request it is a flat 17.88 ms, independent of model size or GPU count.**

**The coefficient is linear, not a power law.** The guide prints `Coefficient_model = 0.062 × TTFT_median^0.44`, which does not reproduce its own calibration table. The workbook settles it: every one of the 30 model rows satisfies

```
Coefficient_model = 0.140909… × TTFT_median      [ms per input token]
```

and `0.062 ÷ 0.44 = 0.1409090909`. The published formula is a mis-parse of a typeset fraction — the `0.44` is Mistral-7B's median TTFT in seconds, a divisor, not an exponent.

| Model | Median TTFT (s) | Guide coefficient | `0.1409 × TTFT` |
|-------|-----------------|-------------------|-----------------|
| GPT-5.1 | 1.11 | 0.16 | 0.1564 |
| Mistral 7B | 0.44 | 0.062 | 0.0620 |
| Claude Sonnet 4.5 | 1.63 | 0.23 | 0.2297 |
| Gemini 3bc | 2.83 | 0.40 | 0.3988 |

Sarathi-Serve (Agrawal et al. 2024, arXiv 2403.02310, Fig. 4) provides the physical justification for linear TTFT-in-tokens: prefill is compute-bound with linear operators dominating >80% of runtime. The **cross-model** scaling is Impact'IA's own empirical fit, and it uses a system-level observable (OpenRouter median TTFT, which includes queuing and network latency) as a proxy for compute efficiency.

**EcoLogits implementation.** `feat/prefill-energy-dag` adds a `gpu_prefill_energy` DAG asset returning a `RangeValue` bounded by two independent derivations:

```python
path_a_low  = gpu_energy_per_token_value * PREFILL_EFFICIENCY_LOW  * input_token_count   # 0.035 (was 0.15)
path_a_high = gpu_energy_per_token_value * PREFILL_EFFICIENCY_HIGH * input_token_count   # 0.11  (was 0.25)
path_b      = gpu_energy_per_token_value * t_prefill_s / decode_latency_per_token
```

Path A treats prefill as a fixed fraction of decode's per-token energy — originally 15–25%, now 3.5–11% (see below); Path B assumes the GPU draws its decode-average power for the duration of prefill. `request_it_energy` becomes `server_energy + gpu_required_count * (gpu_energy + gpu_prefill_energy)`.

> **Defect found and fixed (`b6ada3f`).** The branch computed the intercept as `PREFILL_INTERCEPT_BASE_MS * gpu_required_count` at both call sites, which inflated time-to-first-token up to 32× on a large MoE. The branch's own comment stated the contradiction in one line: `# fixed overhead per request (ms); scaled by gpu_required_count`. The shared expression is now extracted into `prefill_latency()`, the GPU scaling is removed, and `gpu_required_count` is dropped from both asset signatures.

**CLEER's estimates narrow the range.** CLEER's method is structurally EcoLogits' Path B: the ratio of input-token to output-token energy is *(prefill seconds per input token) × (output tokens per second)*. The difference is the source of the first factor. CLEER regresses TTFT against prompt length for each model, while Impact'IA scales a single Mistral-7B anchor by median TTFT. Its technical report (figure 11) gives per-token accelerator energy for three models:

| Model | Basis | Wh per output token | Wh per input token | Input ÷ output |
|-------|-------|--------------------:|-------------------:|---------------:|
| Kimi K3 | Measured, B300 EP8, batch 384 | 2.41 × 10⁻⁴ | 1.33 × 10⁻⁵ | **5.5%** |
| Gemini 3.7 Flash | TPU calibration | 4.53 × 10⁻⁵ | 2.39 × 10⁻⁶ | **5.3%** |
| Claude Sonnet 4.5 | Proxy estimate | 1.05 × 10⁻⁴ | 3.69 × 10⁻⁶ | **3.5%** |
| *EcoLogits, Sonnet 4.5* | Path B / Path A | | | *0.7% / 15–25%* |
| *Watershed* | Asserted | | | *33%* |

CLEER's 3.5–5.5% sits inside EcoLogits' range but 3–7× below Path A's bounds and 5–8× above Path B, and it rules out Watershed's 1:3 outright. One bias runs in EcoLogits' favour: CLEER prices prefill at *mean* serving power, which Annex B measures at 44–59% of TDP, whereas prefill is compute-bound and runs near peak. Correcting for that could roughly double CLEER's input energy, to ~7–11%, which is still below Path A's lower bound. **Path A's 0.15–0.25 was the part of the branch that the evidence did not support.**

> **Path A recalibrated (`feat/prefill-energy-dag`).** `PREFILL_EFFICIENCY_LOW` is now 0.035 (CLEER's lowest, Sonnet 4.5) and `PREFILL_EFFICIENCY_HIGH` 0.11 (CLEER's highest, 5.5%, doubled for near-peak prefill power). The two-path `RangeValue` structure is unchanged. For Sonnet 4.5 at 5,000 input / 500 output tokens, request energy is 0.75–2.36 Wh through `llm_impacts()` (world mix, v0.11.2 catalogue; 0.79–2.41 Wh on the branch's older catalogue). The branch is 19 commits behind v0.11.2 and needs a rebase before review.

### 3.2 In-DC network gear (Gap #2)

EcoLogits has no network gear model. Impact'IA adds one for inference:

```
E_réseau = N_GPU|server × (P_fw × Ratio_fw + P_rtr × Ratio_rtr + P_sw × Ratio_sw)
           × Latence / (3600 × N_GPU|server × Batch)
```

| Component | Power | Ratio | Embodied GWP | Hardware (ResilioDB) |
|-----------|-------|-------|--------------|----------------------|
| Firewall | 0.095 kW | 0.0358 | 1,073 kgCO₂eq | Fortinet FortiGate 100E |
| Router | 0.09 kW | 0.286 | 2,440 kgCO₂eq | Juniper PTX10002-36QDD |
| Switch | 0.09 kW | **1.468** | 1,634 kgCO₂eq | Arista 7050TX3-48C8 |

The blocker for adoption is that the embodied values are ResilioDB-derived with no open equivalent. BoaviztAPI would need new archetypes for these three device categories. See §5.2 for the switch ratio problem, which the open release did not fix.

### 3.3 Building / facility embodied (Gap #3)

EcoLogits models the facility only through PUE on the energy side; there is no embodied term for building and cooling infrastructure. Impact'IA adds:

```
I_batiment_emb = (E_GPU + E_server + E_réseau) × FE_batiment
```

**The factor changed at open-sourcing.** The guide prints 0.046 kgCO₂e/kWh in the glossary and 0.0408 in the RAG section, both sourced to "RCP Cloud" — not publicly retrievable. The workbook uses **0.01 kgCO₂e/kWh**, sourced to **Hubblo (RCP ADEME)**. That is 4.6× lower and independently checkable. The internal 0.046 / 0.0408 discrepancy is therefore moot, but anyone quoting the published guide is now 4.6× high on this term.

**CLEER corroborates the workbook value independently.** It applies 7 gCO₂e/kWh of *facility* energy, from Google's TPU life-cycle assessment. At its PUE of 1.45 that is 10.2 g per kWh of *IT* energy, the basis Impact'IA uses — within 2% of Hubblo's 10 g, from an unrelated source. The building term is now the best-corroborated factor EcoLogits lacks.

### 3.4 Embodied hardware — four estimates of the same accelerator

This is where the frameworks diverge most, and where the previous revision's headline recommendation was wrong.

**Per H100 80GB accelerator:**

| Source | kgCO₂e | Basis |
|--------|--------|-------|
| Boavizta | 575 | Live BoaviztAPI GPU component |
| ResilioDB (Impact'IA) | 366.54 | Now readable in the open-sourced workbook |
| ADEME (EcoLogits) | 273 | Lees-Perasso et al. Table 44, incl. distribution and EOL |
| NVIDIA (derived, Watershed and CLEER) | 164 | 1,312 kgCO₂e HGX baseboard ÷ 8, imec background data |

A **3.5× spread for identical hardware**, driven by fab-emission background databases rather than by hardware or boundary differences. No framework in this comparison propagates the resulting uncertainty.

**Per populated 8-GPU node:**

| Framework | GPU × 8 | Server | Total | ÷ EcoLogits |
|-----------|---------|--------|-------|------------:|
| EcoLogits | 273 × 8 = 2,184 | 5,700 | **7,884** | 1.00 |
| *CLEER, host tray added absolutely* | 1,312 | 5,700 | (1,312 + 5,700) × 1.12 = **7,853** | *1.00* |
| Impact'IA (ResilioDB) | 366.54 × 8 = 2,932 | 3,952.3 | **6,885** | 0.87 |
| CLEER, as published | 1,312 | ~3,440 (implied) | 1,312 × 3.62 × 1.12 ≈ **5,325** | 0.68 |
| Watershed | 1,312 | — | **1,312** | 0.17 |

Impact'IA's total is 0.87× EcoLogits'. An earlier version of this analysis called EcoLogits' server term an outlier by 2.7–4.8×; the previous revision retracted that on the strength of Impact'IA's glossary figure of 7,670 (0.97×). The open-sourced factors narrow the agreement but do not overturn the retraction — **two independently-sourced LCAs land within 15% of each other, and both sit 5–6× above Watershed's vendor-PCF-derived figure.** Watershed is the anchor that looks unusual, not EcoLogits.

**CLEER explains why.** It starts from the same NVIDIA baseboard figure as Watershed, then adds the host tray using **EcoLogits' own host share**: 72.4% of the machine, cited as "Boavizta/EcoLogits 8 × A100 server". The value matches (5,700 ÷ 7,884 = 72.3%), but the label is wrong, because EcoLogits' reference is the 8×H100 `p5.48xlarge`. The choice that matters is applying the share as a *ratio* (×3.62) to NVIDIA's low GPU figure, rather than adding Boavizta's 5,700 kg as an absolute. As a ratio, the host tray shrinks to ~3,440 kg. Added absolutely, CLEER would land at 7,853 kg, within 0.4% of EcoLogits. Two conclusions follow:

1. **Watershed's outlier is a missing host tray, not a low GPU value.** CLEER uses the same GPU number and lands 4× higher just by adding the host.
2. **The remaining CLEER–EcoLogits gap is a method choice, not a data disagreement.** Scaling a ratio from one LCA onto a GPU value from another carries the second database's lower fab background into the host tray, which contains no GPU silicon at all. Adding the host tray absolutely keeps the two sources independent.

CLEER converts the machine total into an intensity per accelerator kWh: `I_emb = M / (L × 8,760 × P̄_acc)`. With a 3-year life and 2.24 kW (40% of the 5.6 kW tray TDP), that gives 90 g/kWh. The 40% happens to equal Greenly's load factor, but it is below CLEER's own Annex B measurement of 44–59% active-serving power. The choice is defensible because the denominator should include idle hours, but it is not the measured figure.

The actionable conclusion is not to change a constant. It is that the interval is real, large, and unpropagated — and EcoLogits already has `RangeValue`.

### 3.5 SNCF's own measurement of the gap

The open-source release includes *"Impact'IA vs Ecologits — Comparaison des périmètres modélisés"* (2026-09-10), comparing both tools over the 24 models common to each.

| Quantity | Mean ratio (Impact'IA ÷ EcoLogits) | Range |
|----------|-----------------------------------|-------|
| Electricity | 2.5× | 1.4 – 5.1× |
| Carbon | 2.4× | — |
| Water | 32.3× | — |

The electricity spread is not noise: **it tracks model size inversely**, because Impact'IA's fixed overheads (app front, in-DC network, building, request embedding) do not scale down with the model. Small models such as Gemini 2.5 flash lite (5.1×) and GPT-5 nano (4.9×) show the widest gap; frontier models such as Gemini 2.5 pro and GPT-5.2 pro sit at 1.4×.

The water figure is a unit mismatch rather than a disagreement — litres against AWARE-weighted m³ eq (§4.2), plus embodied water that EcoLogits does not model at all (ResilioDB gives 101,500 L eq per GPU and 1,540,630 L eq per server).

Two further figures from the same deck: the training share of total impact has a **median of 13% and a maximum of 63%**, and non-GPU infrastructure is roughly one third of inference (median 28%, max 42%).

> **One claim in that deck does not hold.** Its scope table marks EcoLogits ✗ for non-GPU server components, while Impact'IA's own factor library cites "Ecologits v0.9" as the source for its 1.2 kW non-GPU server power. The deck imports the value from the tool it marks as lacking it. The building and app-front rows of that table are fair; this one is not.

### 3.6 Operational energy — CLEER against EcoLogits

This is the first comparison in this document between EcoLogits and an independent engine built on new measurements. Claude Sonnet 4.5 is the overlap: it is in EcoLogits' repository, and CLEER rates its estimate at 0.917 confidence, its "strong" band. Figures are **GPU or accelerator energy only**, before host, idle and PUE, from `compute_llm_impacts_dag()` at the v0.11.2 repository's parameter bounds. GPU energy per token depends on parameter counts only, so the throughput and TTFT refresh in v0.11.2 leaves the Sonnet row unchanged:

| Workload | EcoLogits parameters | EcoLogits GPU energy | CLEER / reference | EcoLogits ÷ reference |
|----------|----------------------|---------------------:|------------------:|----------------------:|
| Sonnet 4.5, 1,000 output tokens | 440B total, 44–132B active, 16 GPUs | 1.05–1.85 Wh | 0.105 Wh (CLEER) | **10–18×** |
| Gemini 3.7 Flash, 1,000 output tokens | 750B total, 75–200B active, 32 GPUs | 2.66–4.94 Wh | 0.045 Wh (CLEER) | **59–109×** |
| *Gemini 2.0 Flash, 300 in / 1,000 out* | *v0.11.1 only; removed in v0.11.2* | *1.05–1.99 Wh* | *0.14 Wh (Google disclosure)* | *7.5–14×* |

**Gemini 3.7 Flash is new in v0.11.2 and is now the widest gap in this document.** CLEER's figure is its TPU calibration, anchored on Google's 0.14 Wh accelerator-only median prompt (Elsworth et al.) rather than an independent measurement, so it inherits Google's data and CLEER's 300/1,000 token split. Most of the gap is GPU count: the 750B placeholder, shared by Gemini 3.6, 3.7 and 3.8 Flash, needs 32 H100s at 16-bit, and the per-GPU floor alone gives 32 × γ = 1.30 Wh per 1,000 tokens — 29× CLEER before any parameter enters. A TPU-served model is also being priced on H100s.

The Gemini 2.0 Flash row is kept for continuity. Its reference is Google's own measured figure rather than a CLEER estimate, and even at a third of the assumed output EcoLogits stays at least 2.5× high. EcoLogits gave that model the same 440B / 44–132B range as Sonnet 4.5 and Gemini 2.5 Flash, which looks like a placeholder.

**This retires the "operational energy agrees well" finding** in §6. That agreement was between EcoLogits' ML.ENERGY regression and Watershed's Luccioni-derived defaults — both built on older A100- and H100-era measurements — and Watershed's hyperscaler default (0.96 Wh/1k) is itself 5–9× CLEER's Sonnet figure, depending on whether its intensity is read as including the host. Oviedo's ~25% validation of ML.ENERGY confirms the regression against its own data; it says nothing about current production serving.

**What drives the gap — tested against ML.ENERGY's current data.** The leaderboard's published per-model results (`ml-energy/leaderboard`, `public/data`) report `energy_per_token_joules` for the *whole deployment*: for example, 1,701 W across two B200s ÷ 470 tokens/s = 3.62 J. EcoLogits' regression is stated as per-GPU and is then multiplied by its GPU count, so a double count was the first suspect. **It is ruled out.** Across 259 H100 configurations, EcoLogits' `f_E` reproduces measured energy divided by GPU count with median ratios of 1.02, 0.95 and 0.93 for 8-, 4- and 2-GPU runs, while undivided deployment energy scales with GPU count (8.16, 3.78, 1.86). The fit was normalised per GPU and is faithful to its data.

ML.ENERGY's own measurements span the gap. Qwen3-235B-A22B is the closest large mixture-of-experts model to EcoLogits' Sonnet placeholder:

| Configuration | Measured, Wh per 1,000 output tokens |
|---------------|-------------------------------------:|
| H100 × 8, batch 64 | 0.665 |
| H100 × 8, batch 256 | 0.304 |
| B200 × 4, batch 64 | 0.568 |
| B200 × 4, batch 512 | 0.129 |
| B200 × 4, batch 4,096 | 0.067 |
| *EcoLogits for the same model (8 GPUs, batch 64)* | *0.425* |
| *CLEER, Claude Sonnet 4.5* | *0.105* |

At batch 64, EcoLogits is if anything *below* the measurement. At the batch sizes CLEER infers from observed throughput, and on current hardware, ML.ENERGY lands in CLEER's range. **The disagreement is therefore not between CLEER and ML.ENERGY; it is between ML.ENERGY and how EcoLogits samples it.** Three modelling choices compound:

| Driver | Mechanism | Effect on Sonnet 4.5 |
|--------|-----------|---------------------|
| **Batch fixed at 64** | Measured energy per token keeps falling with batch, roughly as B^-0.4 to B^-0.7: 4.4× from batch 64 to 512 for Qwen3-235B on B200. | The largest single factor |
| **Per-GPU floor in the fit** | `f_E = α·e^(βB)·P + γ` decays to the constant γ = 4.05 × 10⁻⁵ Wh per token per GPU by B ≈ 200, so raising the batch alone cannot follow the measured decline. On B200 at high batch, measured per-GPU energy falls to 1.7 × 10⁻⁵, under γ. | Floor of 0.65 Wh/1k at 16 GPUs — still 6× CLEER at infinite batch |
| **GPU count from 16-bit weights on 80 GB** | 440B × 2 bytes × 1.2 → 16 H100s. FP8 on 80 GB gives 8; FP8 on B200 gives 4. | Multiplies the floor 2–4× |
| H100-only, batch ≤512 filter | Excludes exactly the B200 and high-batch data where the curve keeps falling | Locks the first three in |

Model size (44–132B active, a shared placeholder) adds the remaining 1.0–1.8× spread. The fix is a refit on the current leaderboard with B200 data, a power law in batch rather than an exponential with a per-GPU floor, and batch as a `RangeValue` (e.g. 64–512) rather than a constant. This is an engineering change to EcoLogits' sampling of an open dataset, not a dispute over measurements.

**SNCF's comparison sits on top of this.** Impact'IA reads 2.5× EcoLogits on electricity (§3.5), and its operational core imports EcoLogits' regression. If CLEER is right, the frameworks that agree with one another are agreeing on a number an order of magnitude too high for frontier closed models on current hardware.

---

## 4. Indicator reconciliation

### 4.1 Indicators present only in EcoLogits

| Indicator | Unit | Why absent elsewhere |
|-----------|------|---------------------|
| **ADPe** (abiotic depletion, elements) | kgSbeq | Impact'IA: "trop forte complexification"; limited eco-design levers |
| **PE** (primary energy) | MJ | Same justification |

ecoact-responsible-ai reports both, because it inherits them from EcoLogits. CLEER reports only energy and GWP — not even water. Its CSV carries `water_onsite_l` and `water_offsite_l` columns that are absent from the schema and zero in every row.

### 4.2 Water — two incompatible indicators

| | EcoLogits WCF | Impact'IA WU |
|--|--------------|-------------|
| **Unit** | Litres | m³ eq (AWARE-weighted) |
| **Standard** | Li et al. (operational WUE) | ISO 14046 via AWARE |
| **Formula** | `E_IT × (WUE_onsite + PUE × WUE_offsite)` | `E_IT × WU_model × A_ware`, `A_ware = 1.4` |
| **Captures** | Volume consumed by cooling and off-site generation | Scarcity-weighted impact potential |
| **Embodied** | Not modelled | Modelled (ResilioDB) |

These are **different indicators under ISO 14044**, not different units of one quantity. No conversion factor exists. EcoLogits could derive `WU_m3 = WCF_litres / 1000 × A_ware` without new data collection, but the embodied component would still be missing — which is most of the 32.3× gap in §3.5.

### 4.3 Location-based vs market-based

A direct, unreconciled conflict between two 2025–26 standards. ISO/IEC 21031:2024 Clause 12 **forbids** market-based measures; ITU-T L.1801 clause 8.1.3.2 NOTE 4 **prefers** them; Watershed and GHG Protocol Scope 2 require dual reporting. EcoLogits and ecoact-responsible-ai are both location-based only.

Greenly is the most explicit of the sources on this point, and lands on the same side as EcoLogits. It applies location-based accounting *"even though cloud providers subscribe to numerous renewable energy contracts,"* on the grounds that it is **more representative of the real physical impact on the grid** and keeps consistency with the rest of its factor library. That is a useful citation: a commercial platform with a direct commercial incentive to report flattering numbers declining to use its clients' providers' PPAs.

CLEER independently reads the standards the same way. Its alignment annex classifies SCI for AI as location-based and L.1801 as "market-based prioritized" — the conflict this section describes — and it resolves it as Watershed does: location-based primary, with market-based reported alongside but set equal to location-based unless instruments are attributable to the specific capacity used.

**Its dashboard does not use its own default grid factor.** All 306 rows of the published dataset compute operational carbon at exactly **640 gCO₂e/kWh**. That is the behind-the-meter gas *override*, which the method reserves for providers with documented exposure. It is applied uniformly to all 51 models, including Google's TPU-served Gemini. The method's US default of 410 g would make every operational figure 36% lower. `meta.json` compounds this by advertising **730 g** and the superseded `-0826` engine and method versions, while the numbers reproduce the 0926 factors exactly. Both are unchanged at `c0253b4` (2026-10-08): the two commits since launch touch only the dashboard's image download and methodology links.

The implication is unchanged — the basis must be an explicit, labelled parameter, never a silent default and never replacing location-based. CLEER adds a second lesson: the grid factor needs to be labelled at the same level of detail, because the rung chosen moves results by 1.56×.

### 4.4 Functional units

| Framework | Functional unit |
|-----------|----------------|
| EcoLogits | Per request |
| Watershed | kgCO₂e per MTok |
| SCI for AI | Intensity per functional unit (two scores) |
| ecoact-responsible-ai | Project-month, plus `sci_per_token` |
| Impact'IA | Project-year |
| CLEER | Per token internally; per "session" of six undisclosed workloads in the public dataset |
| L.1801 | Per functional unit, byte-based examples |

Four of these want per-token intensity and EcoLogits reports per request. CLEER computes per token but withholds it from the public release. ecoact-responsible-ai already hand-rolls the conversion, which is evidence the helper belongs upstream.

### 4.5 Spend-based estimation — three distinct designs

Three of these frameworks accept spend as an input, and they solve it three different ways. The ordering is not a matter of taste; it is a matter of how far the money is from the physics.

| Design | Framework | Mechanism | Weakness |
|--------|-----------|-----------|----------|
| **Sector factor** | Watershed Spend Tier | Published EEIO/sector factor × procurement spend | Overestimates 2.5–3.6×. Nothing physical enters the calculation. |
| **Self-derived ratio** | Greenly "other services" | Carbon-per-euro ratio computed from *its own* physically-modelled compute, storage and transfer, then applied to the residual | Only as good as the physical categories, and only valid for services resembling them. But it is internally calibrated rather than borrowed. |
| **Price inversion** | ecoact-responsible-ai | Invert provider API list prices → token count → ordinary activity-based path | Depends on list-price accuracy and breaks on negotiated or bundled pricing. The output is fully physically modelled. |

**ecoact is working on the price-inversion weakness.** An unmerged branch (`feat/llm-pricing-refresh`, 2026-10-02) refreshes list prices weekly from three free aggregators in fixed precedence — models.dev, then LiteLLM, then OpenRouter — and flags any row where sources disagree by more than 5% without changing the price. It also replaces the seed's blanket half-price batch assumption with a derived factor (observed 0.5–1.0) and records whether each factor was published or assumed. That fixes staleness and provenance; negotiated and bundled pricing remain out of reach.

Greenly's variant is the useful middle finding: it is the only one that admits a spend fallback *is* needed for a residual and then restricts it to a ratio it derived itself, which is a materially better idea than importing a sector average. Its own published range for that ratio — **0.02–0.2 kgCO₂e/€**, a factor of 10 — is simultaneously the best available argument for why no spend method should be a headline number.

For EcoLogits the conclusion is unchanged and now better supported: a measurement library should not ship a sector-factor fallback. If a spend path is ever wanted, ecoact's price inversion is the right design and Greenly's self-derived ratio is the right fallback for whatever it cannot reach.

---

## 5. Verified corrections

Findings from five source-verification passes, one adversarial fact-check, one pass against the Impact'IA workbook, one pass against CLEER's documents and dataset, and a re-check of every source on 2026-10-12. Grouped by owner, including this document's own errors.

### 5.1 Against Impact'IA

| Claim | Finding |
|-------|---------|
| `P_HDD` = 0.0095 vs 0.095 kW | **Resolved: 0.0095 kW.** `Bibliothèque_FE` row 10, Seagate Exos 30 TB via Kitguru. The formula value was right; the glossary had the typo, as predicted. Item closed. |
| `FE_batiment` = 0.046 from "RCP Cloud" | **Superseded: 0.01 kgCO₂e/kWh**, Hubblo (RCP ADEME). 4.6× lower and publicly retrievable. |
| `Coefficient_model = 0.062 × TTFT^0.44` | **Wrong in the guide.** The workbook is exactly linear at `0.140909 × TTFT` across all 30 models. |
| Scope table marks EcoLogits ✗ for non-GPU server | **Contradicted by their own factor library**, which cites Ecologits v0.9 as the source for that value. |
| `Ratio_usage_switches` = 1.468 | **Still present** (`Bibliothèque_FE` row 34, ADEME-ARCEP) and still labelled a percentage in `Calcul!L203`. A utilisation fraction above 1 is impossible; this is almost certainly a redundancy count. Unchanged at open-sourcing, so the critique stands. |
| R&D multiplier = 4, "valeur médiane" | **Confirmed in the implementation** (`Calcul!N81/N83/N86` = `N$90*4`). The cited literature gives 9 (OpenAI), 4.42 (MiniMax) and 8.13 (Z.ai), so 4 is below all three central estimates. The critique now stands against the code, not just the prose. |
| `ε_total` decomposition | **Confirmed.** `Calcul!N115` applies `0.5 × 0.5 × (1/PUE) × 0.7 ≈ 0.157`. Four point estimates, no interval, unchanged. Column N inconsistently uses `(0.85 × 0.85)` in places. |
| FLOPS time coefficient 0.0006 vs 0.017 | `Calcul!N92` = `10^(0.0006 × Durée + 17.151) × (P_total × 10⁹)^0.541`. Only 0.0006 is implemented; 0.017 is never used. The 36-order-of-magnitude sensitivity is a documentation hazard, not a live defect. |
| Marginal vs Mistral's average, "omits grid mix" | **Retracted.** The guide anticipates the objection explicitly — it says the Mistral figure is "closer to an average impact, although presented as marginal" — and it does name emission factors and LCA databases as a cause. |

### 5.2 Against Watershed

| Claim | Finding |
|-------|---------|
| Llama 3.3 70B at 11,390 tCO₂e / 7.0M GPU-hours | Meta's card publishes three incompatible figures: 11,390 t at 39.3M GPU-hours (the 3.1 family aggregate), 12.9 t at 7.0M (current GitHub table), and 2,040 t at 7.0M (NVIDIA and Hugging Face mirrors). Only 2,040 reproduces arithmetically. Watershed anchored its 10,000 t assumption — and the 32–56% training share — on the largest of the three. |
| 3:1 decode-to-prefill ratio "per Splitwise" | Not in the paper. Splitwise analyses provisioned power for capacity planning, and its Insight VI is that decode uses the GPU power budget *less* efficiently than prefill. Also 0.96÷0.32 and 2.1÷0.70 are both exactly 3.0, so `EI_in` and `EI_out` are one asserted number, not two measurements. |
| Hosts, racks, networking and DC construction add 25–40% "per OCP methodology" | The OCP Embodied Carbon Disclosure Base Specification v1 contains no percentages — it is a cradle-to-gate disclosure taxonomy with no default values. The uplift is also never applied: 164 ÷ 9,600 = 0.01708, exactly the headline `E_emb`. |
| Reasoning worst case 113× baseline | Hugging Face publishes 150–700×, max ~697%. 113× traces to Jin et al. on reasoning-token expansion. Understates by ~6×. |
| 10¹⁴ lifetime tokens as amortisation denominator | One to two orders too low. OpenAI's API alone does 8.6 × 10¹² tokens/day; Google reports ~10¹⁴/day. Defensible central estimate is 10¹⁵–10¹⁶. Combined with the Llama error, training is a **small** term for widely deployed models. |
| Elsworth reports 40–60% utilisation; Luccioni supports 0.70/2.1 Wh per 1k tokens | No utilisation figure appears in Elsworth. Luccioni measures per *inference* (0.047 kWh/1,000) and reports no output lengths, so the per-token defaults need an unstated ~22-tokens-per-inference assumption. |
| PACT Pathfinder v2 requires refresh within two quarters; Scope 3 revision proposes an AI Cat. 1 spec | PACT v2 is withdrawn (v3, April 2025) and its validity period is three years. No software/cloud/AI Category 1 specification appears in the Scope 3 revision's Phase 1 update. |

### 5.3 Against EcoLogits

| Claim | Finding |
|-------|---------|
| `feat/prefill-energy-dag` ports Impact'IA correctly | The coefficient was right; the intercept was scaled by `gpu_required_count`. **Fixed in `b6ada3f`** — see §3.1. |
| `SERVER_EMBODIED_IMPACT_GWP = 5700` reproduces from the documented curl | It no longer does. BoaviztAPI began modelling GPUs inside p5 instances and now returns 10,334, so anyone following the docs today double-counts accelerators. The constant is still correct as the non-GPU subtotal; the documentation is not. |
| 3-year hardware lifespan "per Ostrouchov et al. (2020)" | Ostrouchov is a survival analysis over Titan's *six-year* productive period, proposes no service life, and its data are used publicly to argue for six years or more. Impact'IA imports the same 3-year figure *from EcoLogits*, so this is one assumption counted twice across two frameworks, not two independent agreements. |
| Nov 2025 blog names NVIDIA's PCF as the GPU source | Superseded in March 2026. |
| Gemini 3.6, 3.7 and 3.8 Flash at 750B total, 75–200B active (v0.11.2) | **One placeholder for three models**, and sized at 16-bit it puts a TPU-served model on 32 H100s. The per-GPU floor alone gives 1.30 Wh per 1,000 output tokens, 29× CLEER's figure for Gemini 3.7 Flash (§3.6). |

### 5.4 Against ecoact-responsible-ai

| Claim | Finding |
|-------|---------|
| "Team habits" covers commute, office energy and meals | Documented in MkDocs and the README, absent from the orchestrator. Only team devices are computed: the `transport_emissions` table is never seeded, office energy factors are seeded but reused only as storage carbon intensity, and the meal constants are unreferenced. The published methodology overstates implemented scope. |
| Claude Opus 4.5 overrides (`claude-4.5-opus-high` and two variants) | **Swapped on `main`:** 670B active and 200B total, so active exceeds total. The fix (200 active, 670 total) is on the unmerged `feat/cursor-model-catalog-entries` branch, which the previous revision read as if it were the release. Under EcoLogits' formula the two errors partly cancel — 8 GPUs at 670B active gives 3.39 Wh per 1,000 output tokens, inside the 2.52–4.95 Wh of EcoLogits' own Opus 4.5 entry — so the reported figures are not far off, but for the wrong reason. |

### 5.5 Against this document and common usage

| Claim | Finding |
|-------|---------|
| Operational energy agrees well across frameworks; embodied is where divergence lives (previous §6) | **Retracted.** The agreement was between EcoLogits and Watershed, two sources resting on older H100-era measurements. CLEER, the first engine built on current-hardware measurements, puts EcoLogits 10–18× high for Claude Sonnet 4.5 and 59–109× high for Gemini 3.7 Flash, and Google's own Gemini disclosure puts it 7.5–14× high. Operational energy is now the larger divergence. The cause is EcoLogits' fixed batch of 64, a per-GPU floor in its fit, and 16-bit GPU sizing, not ML.ENERGY's data. See §3.6. |
| EcoLogits and Impact'IA sit "roughly 4×" above Watershed's embodied node figure | 5–6×: 7,884 and 6,885 against 1,312. |
| SCI for AI forbids market-based in its own text, ratified 17 Dec 2025 | **Ratification confirmed** by GSF's announcement of 17 Dec 2025; this document previously marked it unverified because the repository's status files said pre-draft. The rest stands: the Exclusions clause exists only on the `dev` branch, the prohibition is real and normative but comes from ISO/IEC 21031:2024 Clause 12, and `main` gives `SCI = C / R`. The announcement does not say which branch is the ratified text. |
| L.1801 mandates separate training/inference in Appendix III; units are per image and per second of video | The mandate is normative clause 8.1.6; all L.1801 appendices are informative. Units are byte-based examples; per-image and per-second are SCI for AI's units, conflated. Only climate change is a mandatory impact category. |
| Google reduced per-prompt energy 47-fold year-over-year | 47× is Scope 2 **market-based** emissions. Energy fell 33×; total emissions 44×. Quoting 47× as efficiency overstates the measured improvement by ~40%, and it is the figure most flattered by procurement. |
| Patterson's 88× shows infrastructure efficiency; Strubell showed a huge training run | The 88× is dominated by a compute-estimation error — Strubell assumed a NAS trained full-size models when it used small proxy tasks. Strubell's famous 626,155 lb is the NAS; the actual Transformer (big) run in the same table is 192 lb, ~3,260× smaller. |

### 5.6 Against Greenly

| Claim | Finding |
|-------|---------|
| The cloud methodology measures a client's cloud footprint | **It cannot see an accelerator.** Compute is `vCPU-hours × TDP × 40% load`, and embodied carbon is apportioned as `vCPU claimed ÷ total vCPU on the machine`, benchmarked to a **Dell R740** — a CPU-only 2U server with no GPU in its LCA. A self-hosted LLM inference workload on a GPU instance is therefore billed on its vCPU-hours alone, missing the component that carries essentially all the energy and most of the embodied carbon. On an 8×H100 node EcoLogits attributes 5,700 kgCO₂e to the non-GPU server and 2,184 to the accelerators (§3.4); Greenly's apportionment sees a fraction of the former and none of the latter. |
| 40% average load factor | Defensible for general cloud compute, but it is a constant rather than a measurement, and the article itself notes that providers withhold the actual average-workload figure. For AI inference the true figure is both higher and strongly bimodal between prefill and decode. |
| Refrigerant leakage via ADEME × ARCEP g/MWh | Sound, and unique in this comparison — but pinned to **R-134a** as reference gas. Hyperscale facilities increasingly use lower-GWP refrigerants, so the factor is likely conservative for exactly the data centres running large AI workloads. |

**This is the finding worth carrying out of the comparison.** Greenly is a mainstream commercial carbon platform and this is its documented current method. An organisation measuring its AI footprint through a cloud-billing platform of this design is materially under-counting it, and the under-count grows with how GPU-heavy the workload is. That is a stronger argument for the EcoLogits layer than any single gap item in §9: the incumbent tools are not imprecise about AI, they are structurally blind to it.

In fairness, Greenly never claims to model AI, and API-based LLM usage arrives as vendor spend rather than cloud billing, landing elsewhere in an inventory. The blindness bites specifically on **self-hosted inference and fine-tuning on cloud GPU instances** — which is precisely the deployment an organisation choosing self-hosting for data-sovereignty reasons will have.

### 5.7 Against CLEER

| Claim | Finding |
|-------|---------|
| Dashboard scenario is "behind-the-meter gas", 730 gCO₂e/kWh (`meta.json`) | **Every row is computed at 640 g**, the method's behind-the-meter override, applied to all 51 models, including Google's TPU-served ones. The method reserves that rung for providers with documented exposure; its default of 410 g would make operational carbon 36% lower. `meta.json` also names the `-0826` engine and method while the data reproduces the 0926 factors exactly, and it counts 52 models (36 closed) where the data has 51 (35). |
| Host-tray share of 72.4% from the "Boavizta/EcoLogits 8 × A100 server" | The value is right (EcoLogits: 5,700 ÷ 7,884 = 72.3%), but the reference server is the 8×H100 `p5.48xlarge`. Applying it as a ratio to NVIDIA's 1,312 kg shrinks the host tray to ~3,440 kg against Boavizta's absolute 5,700. This accounts for essentially the whole gap to EcoLogits' 7,884 (§3.4). |
| Gemini calibration "conservatively" assumes 300 input and 1,000 output tokens | It is not conservative for a per-token factor. Spreading Google's fixed 0.14 Wh over more tokens lowers the per-token intensity, so a long assumed prompt is the *optimistic* choice. It would be conservative only for a per-prompt figure, which is not what the dashboard derives from it. |
| Input-token energy uses mean serving power | Prefill is compute-bound and runs near peak power, while Annex B puts mean active-serving power at 44–59% of TDP. Input energy is therefore biased low by up to ~2×. The direction is stated in neither document. |
| Price is rejected as a size proxy | Correctly, with evidence (~85% leave-one-out accuracy without it). But cached-input energy is then set from the provider's *price* ratio (0.10–0.50 of the input price). Using price is reasonable where nothing better exists, but the report argues against it for model size and does not address the inconsistency. |
| Development share "consistent with Watershed's 32–56%" | That range is anchored on the largest of Meta's three incompatible Llama 3.3 figures (§5.2), so it cannot corroborate anything. CLEER's own 58% stands on its own basis — Epoch's 1.52 and SemiAnalysis's 60/40 — and does not need it. |
| "An open, research-based approach" (launch page) | The method and code are open, but the public dataset deliberately excludes per-token intensities, as the schema states, and the token counts behind its workloads. Per-configuration benchmark data needs a data-use agreement, and per-model factors are sold separately as CLEER Feed. Every number an inventory or library would need is outside the open release. The first public issue on the dataset repository (#2, 2026-10-02) asks for the task definitions. |
| The technical report says the carbon method is "forthcoming" | Both were published on 29 Sep 2026. A stale line, but it hides the dependency between the two documents. |

---

## 6. What checked out

Verification is only useful if it can also confirm.

| Verified | Detail |
|----------|--------|
| `GPU_EMBODIED_IMPACT_GWP = 273` | Exactly ADEME Table 44 for an H100 SXM: 235 manufacturing + 35.4 distribution + 2.5 EOL. Caveat: parametric-model output, with no H100 among the eight cards disassembled. |
| `SERVER_EMBODIED_IMPACT_GWP = 5700` | Reproduces as the non-GPU subtotal: live BoaviztAPI returns ~10,300 for the instance, minus 4,601 for the 8 GPUs. |
| GPU energy regression | α, β, γ verified in source. ML.ENERGY is arXiv 2505.06371, vLLM on H100, with batch swept as a primary variable. Oviedo (Joule 2026) validates against it within ~25%. |
| Model repository counts | `models.json` has exactly 339 entries at v0.11.2 (344 at v0.11.1: 25 added, 30 retired, including Gemini 2.0 Flash and Claude Sonnet 4). `video_models.json` has exactly 17, spanning 8 providers, only 2 of which have tracers. |
| Watershed Activity Tier defaults | `EI_in`/`EI_out` 0.32/0.70 and 0.96/2.1, PUE 1.10/1.56, `E_emb` 0.017/0.025, `E_train` 0.1/0.5 all verified exact against Table 2. |
| Watershed FinCo case arithmetic | 13.4 / 9.1 / 5.4 & 3.7 / 4.5 & 3.2 tCO₂e all reproduce, plus the $100k and 13,200/4,400 MTok inputs. |
| Watershed cites neither EcoLogits nor L.1801 | Zero hits for EcoLogits, Boavizta, GenAI Impact, ITU, L.1801 or ETSI across the full 43-page text. |
| Refrigerants absent from every AI framework | Verified by source search: zero occurrences of refrigerant, coolant or R-134a terms in EcoLogits, in the ecoact-responsible-ai repository, or in either CLEER document. Not modelled by Impact'IA, Watershed or SCI for AI either. Greenly is the only framework here that models it. |
| CLEER dataset reproduces its method exactly | All 306 rows: facility ÷ accelerator energy ×2.392 (GPU) and ×2.281 (TPU); embodied 90 and 145 g per accelerator kWh; construction 7.0 g per facility kWh; components sum to totals. The arithmetic is sound; only the scenario label is wrong (§5.7). |
| Building factor: two unrelated sources agree | CLEER's 7 g/kWh of facility energy is 10.2 g/kWh of IT energy at PUE 1.45, against Impact'IA's 10 g (Hubblo). Within 2%. |
| CLEER's PUE attribution to Watershed | Fair. Watershed's Table 2 gives 1.10/1.56, but its detailed FinCo case uses 1.45 from LBNL — the figure CLEER cites. |
| CLEER's uncertainty convention | Statistical terms summed with perfect positive correlation, which is the same conservative choice EcoLogits makes implicitly with `RangeValue` interval arithmetic. |
| ecoact-responsible-ai does not tier data transfer | Verified in `app/seeding/network_transfer_parameters.py`: a single `fiber_fr` factor at 0.00124 kgCO₂e/GB. The inter-region / intra-region split exists only in Greenly. |
| EcoLogits operational energy vs Watershed | Watershed's 0.96 Wh/1k output tokens sits between EcoLogits' dense-70B (0.548) and MoE 37B/671B (3.316) cases. The arithmetic holds, but the earlier conclusion drawn from it — that operational energy agrees across frameworks — is retracted (§3.6, §5.5). |

---

## 7. Three structural conflicts no framework can settle

These are not errors. They are legitimate disagreements between documents built for different purposes, and they determine what an implementation should **expose as a parameter** rather than bake in.

| Axis | Positions taken | Implication |
|------|----------------|-------------|
| **Training emissions** | Amortise into per-token (Impact'IA) · separate per-token line item (Watershed) · keep out of the consumer's score (SCI for AI) · exclude and say so (ecoact-RAI) · production-stage LCA with continual learning reported separately (L.1801) · **allocate the provider's whole development compute to the period by token share (CLEER)** | Keep training separable and separately labelled. Never fold it into an operational per-token figure. CLEER shows the *size* is a framing choice too: amortising a model over 10¹⁵–10¹⁶ lifetime tokens makes training small, while period allocation of all R&D and training at d = 1.5 makes it 58% of the inventory. Both are defensible. A reported share means nothing without the framing. |
| **Electricity basis** | Forbidden (ISO/IEC 21031 + SCI for AI) · required as dual reporting (Watershed, GHG Protocol) · *preferred* (L.1801 8.1.3.2 NOTE 4) · location-primary with market set equal unless attributable (CLEER) · location-only in the implementations | Explicit labelled parameter. Location-based stays the default and is never replaced. A direct, unreconciled conflict between two 2025–26 standards, which CLEER's alignment annex independently records. |
| **Attribution framing** | Marginal (Impact'IA, EcoLogits, ecoact-RAI) · average including idle and reserved capacity (Watershed, Google, CLEER at ×1.10) | Expose the framing rather than switching. Elsworth's measured component split caps the difference at ~1.72×, not the factor of 10 often claimed. |

---

## 8. What EcoLogits has that the others lack

| Capability | EcoLogits v0.11.2 | Others |
|-----------|-------------------|--------|
| Open, tested, versioned implementation | Yes (MIT) | Impact'IA: workbook only. Watershed and SCI: none. ecoact-RAI: yes, but built on EcoLogits. CLEER: dashboard code only; the per-token factors are withheld |
| Per-token factors anyone can use | Yes, for every catalogue model | CLEER: commercial (CLEER Feed); public data is per-session and non-commercial |
| Runtime SDK instrumentation | 7 providers | None |
| Model repository | 339 LLM + 17 video | Impact'IA: 33 models, 4 providers. CLEER: 51 models |
| Interval arithmetic (`RangeValue`) | Yes | CLEER: statistical and systematic tracks. Others: point estimates |
| Per-country electricity mixes | Yes (Our World in Data) | Impact'IA: world average + per-provider. CLEER: region → fleet → US default hierarchy |
| Image / video generation | Yes | Impact'IA: explicitly deferred. CLEER: text only |
| ADPe + PE indicators | Yes | Only via ecoact-RAI, inherited |
| Water | Yes (WCF) | Impact'IA: AWARE. CLEER: none |
| OpenTelemetry export | Yes | None |

### 8.1 What CLEER has that EcoLogits lacks

| Capability | CLEER | EcoLogits |
|-----------|-------|-----------|
| Energy grounded in current-hardware measurement | 2,400+ runs on B300/B200/H200, EP1–EP8, batch 32–512 | One regression fitted on H100 at batch 64 |
| Closed-model size estimation | kNN on capability, context, launch date; ~85% leave-one-out | Per-entry ranges, some shared across unrelated models |
| Per-model prefill slope | Regressed TTFT against prompt length | Single Mistral-7B anchor scaled by median TTFT |
| Cached-token energy | Modelled | Not modelled (§9 item 8) |
| Idle and host from metered data | ×1.10 and ×1.50, sourced | Idle excluded; host from a constant 1.2 kW per 8-GPU node |
| TPU path | Monte Carlo anchored on Google's disclosure | GPU-only hardware model |
| Building embodied | 7 g/kWh facility | No embodied term; the facility appears only through PUE |
| Quantified exclusions | Storage, WAN, end-of-life, each sized against a cut-off | Exclusions stated, not sized |

---

## 9. Integration roadmap

Reordered after the CLEER pass. The prefill bug is fixed; the first open item is now a test of EcoLogits' central energy figure, which outranks every boundary extension because every other term multiplies it.

| Priority | Gap | Raised by | Implementation sketch |
|----------|-----|-----------|----------------------|
| **0 — Free** | Three stale documentation items | Verification | The curl that now double-counts GPUs; the blog naming the superseded GPU source; the Mistral comparison stale by 3.6×. All quotable, all currently wrong. |
| **1 — Bug** | ~~Prefill intercept scaled by GPU count~~ | Impact'IA workbook | **Done (`b6ada3f`).** Dropped `× gpu_required_count`, extracted `prefill_latency()`. |
| **2 — Critical** | Refit GPU energy on current ML.ENERGY data | CLEER + ML.ENERGY | EcoLogits is 10–18× CLEER on Sonnet 4.5, 59–109× on Gemini 3.7 Flash, and 7.5–14× Google's Gemini disclosure (§3.6). Review the shared 750B Gemini Flash placeholder at the same time, since GPU count is the largest driver there. It is not a double count (ruled out against 259 configurations), and ML.ENERGY's own B200 high-batch data lands in CLEER's range. Refit with B200 data and a power law in batch, drop the per-GPU floor γ, make batch a `RangeValue` (64–512), and size GPUs at FP8. Validate on Qwen3-235B-A22B and against Google's 0.14 Wh. |
| **3 — High** | Propagate embodied uncertainty as a `RangeValue` | Verification + CLEER | 3.5× spread across NVIDIA 164 / ADEME 273 / ResilioDB 366.5 / Boavizta 575 for the same H100. Keep the host tray **absolute** — CLEER shows that applying it as a ratio carries the GPU database's background into the host and cuts the node total by a third. |
| **4 — Review** | Input-token prefill energy | Impact'IA + Watershed + CLEER | Path A recalibrated from 0.15–0.25 to 0.035–0.11 against CLEER (§3.1). Remaining work is a rebase onto v0.11.2 (19 commits behind), review and merge. Revisit once roadmap item 2 changes the decode energy that Path A scales. |
| **5 — Medium** | Machine-readable boundary declaration | L.1801 + SCI for AI | Stages in/out, functional unit, electricity basis, grid rung, embodied source. L.1801 clause 8.1.6 requires it; EcoLogits has all the inputs. CLEER's 640-vs-730 label mismatch shows why the grid rung belongs in it. |
| **6 — Medium** | Additive market-based GWP | Watershed + L.1801 | Optional, never default, never replacing location-based, labelled so an SCI consumer discards it and an L.1801 practitioner prefers it. Would also unblock ecoact-RAI. |
| **7 — Medium** | kgCO₂e/MTok normalisation helper | Watershed + SCI for AI | Both use per-token intensity; EcoLogits reports per request. ecoact-RAI already hand-rolls this as `sci_per_token`. It is also the open counterpart to the factor CLEER sells. |
| **8 — Medium** | First-class cached-token handling | ecoact-RAI + Watershed + CLEER | ecoact applies a 1/6 weight on one path and 0 on another for want of a library primitive; CLEER uses the provider's cached-price ratio, 0.10–0.50. Folds into `feat/KV-cache-impacts`, currently 122 commits behind `main`. |
| **9 — Medium** | Selectable marginal vs average basis | Watershed + CLEER | Optional `capacity_factor`, default `None` = current marginal behaviour. CLEER's sourced ×1.10 is a ready default for the average option. |
| **9b — Low** | Refrigerant leakage term | Greenly | The only stage in the matrix that exactly one of eight frameworks models. An optional g/MWh factor on `request_energy`, following ADEME × ARCEP, with a refrigerant selector rather than hard-coding R-134a. Small term, but it is a genuine boundary hole rather than a precision question. |
| **10 — Research** | Training as a separate line item | All six | `RangeValue` denominator 10¹⁴–10¹⁶ under lifetime amortisation, where correcting Watershed's inputs makes training small and SNCF measures a 13% median. CLEER's period allocation makes it 58%. Support both framings and label which one is used, rather than picking. |
| **Rejected** | Spend Tier fallback | Watershed | Overestimates 2.5–3.6×. If a spend path is ever wanted, ecoact's pricing-inversion design is the right one — but it belongs in an inventory tool, not the library. |

### 9.1 Into BoaviztAPI

| Gap | What is needed |
|-----|---------------|
| Network equipment archetypes | A `/v1/component/network` endpoint covering firewall, router and switch. The most tractable gap — it unblocks the in-DC network term for EcoLogits *and* BoaviztAPI users. Open alternatives to ResilioDB exist (ICTFootprint, Ecoinfo). |
| Storage-array archetype | A rack-level HDD archetype complementing the existing per-disk component endpoint. |
| DRAM factor | Flagged for upstream review during embodied cross-validation. |
| B200 / B300 embodied | Specs landed on master (#575, 2026-09-30, unreleased) but without masses or board area, so both inherit the generic large-GPU archetype. Needed before roadmap item 2's B200 refit can carry a matching embodied term. |

### 9.2 Into CodeCarbon / BoAmps

| Gap | What is needed |
|-----|---------------|
| Ground-truth validation | Use CodeCarbon to measure the self-hosted layers Impact'IA models from first principles: local embedding runs, front-end nodes, local fine-tuning. Export via BoAmps `taskStage: inference`. |
| Token metadata in BoAmps | Extend `measure_schema` with optional `input_token_count` and `output_token_count` so token-normalised comparisons are possible across reports. |

### 9.3 Explicitly leave out of EcoLogits

| Stage | Justification |
|-------|---------------|
| End-user terminal | Impact'IA, Watershed, CLEER and EcoLogits independently excluded it. SCI for AI reverses this, and ecoact-RAI models it at the inventory layer — which is the right place. |
| External network (WAN) | ~4% share and outside project scope in most methodologies. CLEER sizes it lower still, at 0.43% (0.17% on a second basis). Note, though, that Greenly puts public-Internet egress at ~40× inter-region intensity, so a flat factor (as in ecoact-RAI) is the wrong shape if this is ever revisited at the inventory layer. |
| Data annotation labour | <0.1% share, not hardware-related. |

---

## 10. Positioning: layers, and now a second engine

| Framework | Question it answers | Granularity | Standing |
|-----------|--------------------|-------------|----------|
| **Impact'IA** | Footprint of this AI project, end to end? | Project-year | Widest modelled coverage of the sources. Now public under CC-BY-NC-SA. Held back by ResilioDB factors that cannot be independently checked, and by inconsistencies the open release did not fix. |
| **EcoLogits** | Footprint of this request? | Per request | **The open engine.** The only general-purpose implementation with usable per-token factors. Inference-only; image and audio on unmerged branches; embodied uncertainty not propagated; operational energy 10–18× above the only current-hardware benchmark. |
| **CLEER** | Energy and emissions of this closed model, per token? | Per token (sold); per session (public) | **The measured engine.** The strongest empirical basis of any source here, and a complete, sized accounting chain. Text only, energy and GWP only. Per-token factors are commercial, and the dashboard's scenario is mislabelled. |
| **Watershed** | What goes in this company's Scope 3 inventory? | Reporting-entity-year | Boundary discipline, tiering, and the only concrete provider-disclosure schema. No implementation, two global constants, several unsupported citations. |
| **SCI for AI** | What makes a reported score conformant? | Intensity per functional unit | The only source with `shall`/`should`/`may`, and ratified (Dec 2025). Widest specified boundary. `main` is thinner than the `dev` branch usually quoted; drops the stage where retraining lives. |
| **ecoact-responsible-ai** | What did this organisation's AI actually cost, this month? | Project-month | A production instance of the corporate-inventory layer, orchestrating EcoLogits and BoaviztAPI. Location-based only; training excluded; several documented modules unimplemented. |
| **Greenly (Cloud)** | What did this organisation's cloud bill cost the climate? | Reporting-entity-month, by service and country | Not an AI layer at all — the incumbent it would have to displace. Strong on billing-derived physical data, refrigerants and tiered transfer; structurally unable to see a GPU. |

**Greenly defines the alternative.** The AI frameworks argue about how precisely to model an accelerator. Greenly is what an organisation gets *today* if it does not adopt any of them: a rigorous, well-sourced, location-based cloud inventory that resolves by service and by country, and that treats an H100 as a handful of vCPU-hours. The gap between the two is not a modelling refinement, it is a missing component.

**The positioning problem has been resolved, but not in EcoLogits' favour.** Previous revisions argued that Watershed's Activity Tier needs per-model energy intensities it cannot supply, that EcoLogits supplies exactly that, and that Watershed cites it nowhere. CLEER's accounting document now states that it "follows the overall structure of Watershed's activity-based AI emissions framework, which identifies model-specific energy per token as its principal missing input." At launch, Sustainable AI Group announced a **design partnership with Watershed** to put CLEER's factors into Watershed's activity-based accounting, with a quote from Watershed's Head of Science. Sustainable AI Group also reviewed Watershed's framework before publication. The hole had EcoLogits' shape; CLEER is set to fill it. As of 2026-10-12 the integration has not shipped and is still described as exploratory, so the position is taken but not yet occupied.

**The two engines are complementary, unequally.** CLEER has the stronger empirical basis, and EcoLogits should adopt its evidence, starting with roadmap item 2. EcoLogits has what CLEER withholds: openly usable per-token factors, runtime instrumentation, a 339-model catalogue, multi-criteria indicators, water and image/video. And CLEER already depends on EcoLogits for its host-tray share. For organisations that need a factor they can audit and reuse commercially, EcoLogits remains the only option. Whether it remains a *credible* option depends on closing the 10× gap in §3.6.

**Engines and inventories are now visibly separate markets.** ecoact-responsible-ai is an inventory built on EcoLogits; Watershed is an inventory that will be fed by CLEER. CLEER's scope — third-party closed models only, with self-hosted and fine-tuned models explicitly out — is exactly complementary to Greenly's, which sees only self-hosted cloud and cannot see its GPUs. **Self-hosted GPU inference falls through both.** Of the tools here, only CodeCarbon measures it directly.

---

## 11. References

| Reference | Used by |
|-----------|---------|
| Agrawal et al., 2024 — Sarathi-Serve, arXiv 2403.02310 (OSDI) | Impact'IA prefill latency; EcoLogits `feat/prefill-energy-dag` |
| Aslan et al. — storage energy intensity | ecoact-responsible-ai storage model |
| Aubakirova et al., 2025 — State of AI (OpenRouter) | Impact'IA training token estimates |
| Bistline et al., 2026 — *Estimating GHG Emissions from AI Use* (Watershed) | Watershed framework |
| d'Orgeval et al., 2026 — LCA of GenAI data centers | Impact'IA training FLOPS approach |
| Artificial Analysis — throughput and TTFT percentiles, Omniscience index, pricing (snapshot 2026-09) | CLEER projection and closed-model size proxy |
| Elsworth et al. — Gemini per-prompt measurement | Idle-capacity and attribution framing; CLEER TPU anchor (0.14 Wh) and §3.6 cross-check |
| EPA eGRID2024 — US average 0.341 kgCO₂e/kWh | CLEER US default grid factor |
| Epoch AI, 2025 — OpenAI 2024 compute allocation | Impact'IA R&D multiplier |
| Epoch AI — Anthropic compute spend (1.52); SemiAnalysis — 60/40 split | CLEER development ratio d = 1.5 |
| Gamazaychikov, Jegham & Luccioni, 2026 — *Closed AI Emissions Calculation* (CAIEC-0926) | CLEER accounting method (§1.6) |
| Jegham, Koh, Gamazaychikov & Luccioni, 2026 — *CLEER Technical Report* (CLEER-Text-0926) | CLEER energy engine (§1.6, §3.1, §3.6) |
| Latif et al. — metered 8×H100 node power | CLEER host-energy remainder |
| LBNL, 2024 — *United States Data Center Energy Usage Report* | PUE 1.45 (Watershed FinCo case, CLEER) |
| ADEME × ARCEP — European data centres; refrigerant leakage g/MWh; network transfer | Greenly cooling, refrigerants and transfer; Impact'IA switch ratio |
| Dell R740 — server LCA | Greenly compute and storage embodied basis |
| GHG Protocol — Scope 2 dual reporting; Scope 3 revision Phase 1 | Electricity basis conflict |
| Greenly, 2026 — *[Cloud] Guide Méthodologique* | Cloud boundary case (§1.5, §5.6) |
| IEA — electricity emission factors | Greenly electricity |
| Green Software Foundation — SCI for AI; ISO/IEC 21031:2024 | Conformance layer |
| Green Software Foundation, 2025-12-17 — *SCI for AI Specification Ratified* | §5.5 ratification status |
| Hoffmann et al., 2022 — Chinchilla scaling laws | Impact'IA training data estimation (rejected approach) |
| Hubblo — RCP ADEME building factor | Impact'IA `FE_batiment` = 0.01 |
| ITU-T L.1801, Feb 2026 (ETSI ES 204 135) | Unification spine |
| Kaplan et al., 2020 — Scaling laws | Impact'IA token-to-FLOPS relationship |
| Lees-Perasso et al., 2026 — GPU embodied impacts (ADEME, NegaOctet) | EcoLogits `GPU_EMBODIED_IMPACT_GWP` = 273 |
| Li et al. — WUE water model | EcoLogits WCF |
| Luccioni et al. — per-inference energy measurement | Watershed Activity Tier defaults |
| ML.ENERGY Leaderboard, arXiv 2505.06371; current results in `ml-energy/leaderboard` `public/data` | EcoLogits GPU energy regression (α, β, γ); §3.6 gap decomposition |
| Mistral AI, 2025 — global environmental standard for AI | Impact'IA training calibration; marginal vs average |
| NegaOctet, 2023 — fibre network transfer, France | ecoact-responsible-ai network factor |
| University of Louisville — storage study | Greenly storage model |
| NVIDIA — HGX H100 product carbon footprint | Watershed `E_emb` derivation |
| Open Compute Project — Embodied Carbon Disclosure Base Spec v1 | Watershed infrastructure uplift (claim not supported) |
| Ostrouchov et al., 2020 — Titan GPU survival analysis | EcoLogits `HARDWARE_LIFESPAN` (contested) |
| Oviedo et al., 2026 — Joule, DOI S2542-4351(26)00114-5 | Independent validation of ML.ENERGY |
| PACT Pathfinder Framework v3, April 2025 | Provider disclosure (Watershed cites withdrawn v2) |
| Patterson et al. — carbon footprint of ML training | Common efficiency claims |
| ResilioDB (Resilio) | Impact'IA hardware embodied values |
| Schneider et al., 2025 — Google TPU life-cycle assessment | CLEER TPU embodied and construction factor |
| SNCF Direction Numérique, 2026-09-10 — *Impact'IA vs Ecologits* | §3.5 measured ratios |
| Sustainable AI Group, 2026 — CLEER dataset v1, `sustainableaigroup/CLEER` `457c70e` (data), `c0253b4` (latest) | §4.3 scenario finding, §5.7 |
| Strubell et al., 2019 — Energy and policy considerations for NLP | Common efficiency claims |

---

*Analysis against EcoLogits `main` at commit `c739e8d` (v0.11.2), with branch state and all other sources re-checked on 2026-10-12. Quantitative figures produced by running `compute_llm_impacts_dag()` and `llm_impacts()` on `feat/prefill-energy-dag` against the v0.11.2 model repository, plus live BoaviztAPI queries. CLEER is read from its two documents (`CLEER-Tech-Report` and `AI-emissions` repositories), its launch page, and its dataset (data at `457c70e`, unchanged at `c0253b4`); per-token values come from the technical report's figure 11, and dataset findings from recomputing all 306 rows. Impact'IA claims are checked against the open-source release (`SNCFdevelopers/ImpactIA`, commit `e946ba0`) — guide, calculator workbook and SNCF's own EcoLogits comparison. ecoact-responsible-ai is read from `main` at v0.1.20 (`e711bde`), with unmerged branches named where used. SCI for AI clauses are cited by branch because GSF's ratification announcement does not say which branch is the ratified text.*
