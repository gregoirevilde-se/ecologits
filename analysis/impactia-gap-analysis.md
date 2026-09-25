# Gap Analysis: AI Emissions Frameworks ↔ EcoLogits

> **Document scope:** analysis against EcoLogits `main` (v0.11.1, commit `3d9c4e8`), with branch state as of 2026-09-24.
>
> **Sources under comparison:**
>
> | Source | What it is | Reference used |
> |--------|-----------|----------------|
> | **Impact'IA** | Project-level calculator (Excel + methodology guide) | [SNCFdevelopers/ImpactIA](https://github.com/SNCFdevelopers/ImpactIA) commit `e946ba0`, CC-BY-NC-SA — guide, calculator workbook, and SNCF's own EcoLogits comparison dated 2026-09-10 |
> | **Watershed** | Corporate Scope 3 Cat. 1 accounting framework | *Estimating GHG Emissions from AI Use*, Watershed, 2026 (lead author John Bistline) |
> | **GSF SCI for AI** | Conformance specification | Green Software Foundation, cited by branch (`main` / `dev`) |
> | **ecoact-responsible-ai** | Deployed corporate inventory application | [SE-Sustainability-Business/ecoact-responsible-ai](https://github.com/SE-Sustainability-Business/ecoact-responsible-ai) v0.1.18, commit `04ce40d` |
> | **Greenly (Cloud)** | Commercial cloud-billing carbon methodology | [*[Cloud] Guide Méthodologique*](https://help.greenly.tech/fr/articles/589259-cloud-guide-methodologique), Greenly, 2026-07-14 |
> | **CodeCarbon / BoaviztAPI / BoAmps** | Measurement, hardware LCA, reporting schema | Referenced throughout |
>
> **Unification spine:** ITU-T L.1801 (approved 2026-02-06, twinned as ETSI ES 204 135).

**These sources sit at different layers and are complementary rather than competing.** Impact'IA is a bottom-up project calculator that needs a per-request engine underneath it. Watershed is a top-down corporate accounting framework that defines what a company must report and deliberately publishes no code. SCI for AI defines what makes a reported score conformant. ecoact-responsible-ai is a working instance of the corporate-inventory layer, and it is built by orchestrating EcoLogits and BoaviztAPI. EcoLogits is the engine underneath all of them — see §10.

**Greenly is included as a boundary case, not as an AI framework.** It models *cloud infrastructure* from billing data and contains no AI-specific modelling whatsoever — no tokens, no model catalogue, and critically no accelerators. It earns a place here for two reasons: it documents what an incumbent corporate carbon platform actually does with an AI workload today (§5.6), and it covers two lifecycle stages that **none** of the five AI frameworks model at all (§1.5).

---

## 0. What changed in this revision

| Area | Change |
|------|--------|
| **Impact'IA is now open source** | The calculator workbook and SNCF's own EcoLogits comparison are public. Every Impact'IA claim below was previously checked against a PDF that could not be followed externally; cell formulas can now be read directly. This closes five open verification items (§5.1–5.5) and revises two factors. |
| **EcoLogits `main`** | v0.11.0 → v0.11.1 (`3d9c4e8`). Documentation and dependencies only; no methodology change. |
| **Gap #1 is implemented** | `feat/prefill-energy-dag` models input-token prefill energy. A defect found against the workbook — the intercept was scaled by GPU count — has been fixed in commit `b6ada3f`. See §3.1. |
| **New framework** | ecoact-responsible-ai added (§1.4). It is a production instance of the layer §10 previously argued was missing. |
| **Boundary case added** | Greenly's cloud methodology (§1.5). No AI modelling, but it exposes two stages absent from every AI framework here — refrigerant leakage and tiered data transfer — and it is the clearest available evidence of how AI workloads are mis-accounted in mainstream corporate carbon platforms. |

**Two earlier conclusions are retired.** The statement that Impact'IA is "unavailable publicly" no longer holds. And the claim that EcoLogits' embodied server term is an outlier by 2.7–4.8× was already retracted; the open-sourced factors narrow the agreement from 0.97× to 0.87× but do not restore the original finding. See §3.4.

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

1. **Refrigerant leakage.** Verified absent from EcoLogits (zero occurrences in source) and from ecoact-responsible-ai (zero occurrences in repo), and not modelled by Impact'IA, Watershed or SCI for AI. This is a real Scope 1 emission for on-premise and a Scope 3 emission for cloud, and the entire AI benchmark omits it.
2. **Tiered data transfer.** Greenly separates public-Internet egress from inter-region and intra-region traffic, and puts Internet at roughly **40× the electricity intensity of inter-region**. EcoLogits excludes WAN entirely; ecoact-responsible-ai applies a single flat factor (0.00124 kgCO₂e/GB, NegaOctet, fibre France) with no tiering.

**Two figures worth carrying forward.** Its stated embodied-versus-operational split is **60/40 in favour of embodied on a low-carbon grid**, inverting to 20/80 on a carbon-intense grid — an independent corroboration that embodied carbon is the dominant term in exactly the French/Nordic regions where AI inference is often sited, and therefore that the unpropagated embodied interval in §3.4 matters. And its monetary carbon intensity spans **0.02–0.2 kgCO₂e/€**, a 10× range that is itself an argument about spend-based methods (§4.5).

**It also disagrees with Impact'IA on scope.** Greenly explicitly excludes building amortisation and employee commute as "difficult to quantify and a minimal share of overall emissions" — the same building term Impact'IA models (§3.3) and the same commute module ecoact documents but has not implemented (§5.4).

**On provider data quality** it reports that only **OVH and AWS** are considered reliable enough to ingest directly, with GCP close and Azure still lacking electricity data. That is independent corroboration that Watershed's Provider Tier is data-starved rather than merely nascent.

---

## 2. Stage-by-stage coverage matrix

Symbols: **M** = modelled · **P** = partial · **B** = in boundary, no method · **E** = excluded with justification · **Meas** = can measure (self-hosted) · **–** = absent.

| Phase | Sub-stage | Impact'IA | Watershed | SCI for AI | ecoact-RAI | Greenly | EcoLogits | CodeCarbon |
|-------|-----------|:---------:|:---------:|:----------:|:----------:|:-------:|:---------:|:----------:|
| **Pre-training** | Data generation & storage | M | – | M | P | P | – | Meas |
| | Data annotation | E | – | M | – | – | – | Meas |
| | R&D / test training | M | B | M | – | – | – | Meas |
| **Training** | Final training run | M | M | M | E | – | – | Meas |
| | Retraining / continual learning | – | – | Gap | – | – | – | Meas |
| **Pre-inference** | RAG embedding | M | P | M | E | P | P | Meas |
| **Inference** | Prefill — input tokens | M | M | P | P | – | **M** | Meas |
| | Decode — output tokens | M | M | M | M | – | M | Meas |
| | Cached tokens | – | M | – | P | – | – | – |
| | **Accelerator (GPU) hardware** | M | M | M | M | **–** | M | Meas |
| | Host system (CPU, DRAM, NIC) | P | M | M | M | **M** | M | Meas |
| | Idle / reserved capacity | E | M | B | E | P | E | – |
| | App front & orchestration | M | P | M | M | M | – | Meas |
| | Observability & monitoring | – | – | M | – | P | – | Meas |
| | Storage, artifacts, caching | P | – | M | M | M | – | Meas |
| | Safety / moderation / routing | – | B | M | – | – | – | Meas |
| | In-DC network gear | M | P | B | – | E | – | – |
| | Building / facility embodied | M | M | B | – | E | P | – |
| | Data-centre overhead (PUE) | M | M | B | M | P | M | – |
| | **Refrigerant leakage** | – | – | – | – | **M** | – | – |
| | External network (WAN) | E | – | B | P | **M** | – | – |
| **End-user** | Terminal / client-side | E | E | M | M | – | – | Meas |
| **End-of-life** | Retirement / decommissioning | M | – | M | P | P | P | – |

**Reading.** *Decode — output tokens* remains the only stage every *AI* framework meets. SCI for AI specifies the widest boundary but supplies no methods for most of it. ecoact-responsible-ai is the only one reaching end-user and team hardware in a shipping product, and the only one to exclude training explicitly. EcoLogits' prefill cell is now **M** rather than **P** — see §3.1.

**The two bolded Greenly-only cells are the reason it is in this table.** Refrigerant leakage is modelled by exactly one of seven frameworks, and tiered WAN transfer by one. The bolded **–** in the accelerator row is the counterpart: the only framework covering refrigerants is also the only one that cannot see a GPU.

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
path_a_low  = gpu_energy_per_token_value * PREFILL_EFFICIENCY_LOW  * input_token_count   # 0.15
path_a_high = gpu_energy_per_token_value * PREFILL_EFFICIENCY_HIGH * input_token_count   # 0.25
path_b      = gpu_energy_per_token_value * t_prefill_s / decode_latency_per_token
```

Path A treats prefill as 15–25% as energy-intensive per token as decode; Path B assumes the GPU draws its decode-average power for the duration of prefill. `request_it_energy` becomes `server_energy + gpu_required_count * (gpu_energy + gpu_prefill_energy)`.

> **Defect found and fixed (`b6ada3f`).** The branch computed the intercept as `PREFILL_INTERCEPT_BASE_MS * gpu_required_count` at both call sites, which inflated time-to-first-token up to 32× on a large MoE. The branch's own comment stated the contradiction in one line: `# fixed overhead per request (ms); scaled by gpu_required_count`. The shared expression is now extracted into `prefill_latency()`, the GPU scaling is removed, and `gpu_required_count` is dropped from both asset signatures.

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

### 3.4 Embodied hardware — four estimates of the same accelerator

This is where the frameworks diverge most, and where the previous revision's headline recommendation was wrong.

**Per H100 80GB accelerator:**

| Source | kgCO₂e | Basis |
|--------|--------|-------|
| Boavizta | 575 | Live BoaviztAPI GPU component |
| ResilioDB (Impact'IA) | 366.54 | Now readable in the open-sourced workbook |
| ADEME (EcoLogits) | 273 | Lees-Perasso et al. Table 44, incl. distribution and EOL |
| NVIDIA (derived, Watershed) | 164 | 1,312 kgCO₂e HGX baseboard ÷ 8, imec background data |

A **3.5× spread for identical hardware**, driven by fab-emission background databases rather than by hardware or boundary differences. No framework in this comparison propagates the resulting uncertainty.

**Per populated 8-GPU node:**

| Framework | GPU × 8 | Server | Total |
|-----------|---------|--------|-------|
| EcoLogits | 273 × 8 = 2,184 | 5,700 | **7,884** |
| Impact'IA (ResilioDB) | 366.54 × 8 = 2,932 | 3,952.3 | **6,885** |

That is 0.87×. An earlier version of this analysis called EcoLogits' server term an outlier by 2.7–4.8×; the previous revision retracted that on the strength of Impact'IA's glossary figure of 7,670 (0.97×). The open-sourced factors narrow the agreement but do not overturn the retraction — **two independently-sourced LCAs land within 15% of each other, and both sit roughly 4× above Watershed's vendor-PCF-derived figure.** Watershed is the anchor that looks unusual, not EcoLogits.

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

---

## 4. Indicator reconciliation

### 4.1 Indicators present only in EcoLogits

| Indicator | Unit | Why absent elsewhere |
|-----------|------|---------------------|
| **ADPe** (abiotic depletion, elements) | kgSbeq | Impact'IA: "trop forte complexification"; limited eco-design levers |
| **PE** (primary energy) | MJ | Same justification |

ecoact-responsible-ai reports both, because it inherits them from EcoLogits.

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

The implication is unchanged — the basis must be an explicit, labelled parameter, never a silent default and never replacing location-based.

### 4.4 Functional units

| Framework | Functional unit |
|-----------|----------------|
| EcoLogits | Per request |
| Watershed | kgCO₂e per MTok |
| SCI for AI | Intensity per functional unit (two scores) |
| ecoact-responsible-ai | Project-month, plus `sci_per_token` |
| Impact'IA | Project-year |
| L.1801 | Per functional unit, byte-based examples |

Three of these want per-token intensity and EcoLogits reports per request. ecoact-responsible-ai already hand-rolls the conversion, which is evidence the helper belongs upstream.

### 4.5 Spend-based estimation — three distinct designs

Three of these frameworks accept spend as an input, and they solve it three different ways. The ordering is not a matter of taste; it is a matter of how far the money is from the physics.

| Design | Framework | Mechanism | Weakness |
|--------|-----------|-----------|----------|
| **Sector factor** | Watershed Spend Tier | Published EEIO/sector factor × procurement spend | Overestimates 2.5–3.6×. Nothing physical enters the calculation. |
| **Self-derived ratio** | Greenly "other services" | Carbon-per-euro ratio computed from *its own* physically-modelled compute, storage and transfer, then applied to the residual | Only as good as the physical categories, and only valid for services resembling them. But it is internally calibrated rather than borrowed. |
| **Price inversion** | ecoact-responsible-ai | Invert provider API list prices → token count → ordinary activity-based path | Depends on list-price accuracy and breaks on negotiated or bundled pricing. The output is fully physically modelled. |

Greenly's variant is the useful middle finding: it is the only one that admits a spend fallback *is* needed for a residual and then restricts it to a ratio it derived itself, which is a materially better idea than importing a sector average. Its own published range for that ratio — **0.02–0.2 kgCO₂e/€**, a factor of 10 — is simultaneously the best available argument for why no spend method should be a headline number.

For EcoLogits the conclusion is unchanged and now better supported: a measurement library should not ship a sector-factor fallback. If a spend path is ever wanted, ecoact's price inversion is the right design and Greenly's self-derived ratio is the right fallback for whatever it cannot reach.

---

## 5. Verified corrections

Findings from five source-verification passes, one adversarial fact-check, and one pass against the Impact'IA workbook. Grouped by owner, including this document's own errors.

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

### 5.4 Against ecoact-responsible-ai

| Claim | Finding |
|-------|---------|
| "Team habits" covers commute, office energy and meals | Documented in MkDocs and the README, absent from the orchestrator. Only team devices are computed: the `transport_emissions` table is never seeded, office energy factors are seeded but reused only as storage carbon intensity, and the meal constants are unreferenced. The published methodology overstates implemented scope. |

### 5.5 Against this document and common usage

| Claim | Finding |
|-------|---------|
| SCI for AI forbids market-based in its own text, ratified 17 Dec 2025 | The Exclusions clause exists only on the `dev` branch. The prohibition is real and normative but comes from ISO/IEC 21031:2024 Clause 12. The ratification claim is unverified — the repo's own status files say pre-draft. `main` also gives `SCI = C / R`. |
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

---

## 6. What checked out

Verification is only useful if it can also confirm.

| Verified | Detail |
|----------|--------|
| `GPU_EMBODIED_IMPACT_GWP = 273` | Exactly ADEME Table 44 for an H100 SXM: 235 manufacturing + 35.4 distribution + 2.5 EOL. Caveat: parametric-model output, with no H100 among the eight cards disassembled. |
| `SERVER_EMBODIED_IMPACT_GWP = 5700` | Reproduces as the non-GPU subtotal: live BoaviztAPI returns ~10,300 for the instance, minus 4,601 for the 8 GPUs. |
| GPU energy regression | α, β, γ verified in source. ML.ENERGY is arXiv 2505.06371, vLLM on H100, with batch swept as a primary variable. Oviedo (Joule 2026) validates against it within ~25%. |
| Model repository counts | `models.json` has exactly 344 entries, `video_models.json` exactly 17, unchanged on `main` at v0.11.1. The 17 span 8 providers, only 2 of which have tracers. |
| Watershed Activity Tier defaults | `EI_in`/`EI_out` 0.32/0.70 and 0.96/2.1, PUE 1.10/1.56, `E_emb` 0.017/0.025, `E_train` 0.1/0.5 all verified exact against Table 2. |
| Watershed FinCo case arithmetic | 13.4 / 9.1 / 5.4 & 3.7 / 4.5 & 3.2 tCO₂e all reproduce, plus the $100k and 13,200/4,400 MTok inputs. |
| Watershed cites neither EcoLogits nor L.1801 | Zero hits for EcoLogits, Boavizta, GenAI Impact, ITU, L.1801 or ETSI across the full 43-page text. |
| Refrigerants absent from every AI framework | Verified by source search: zero occurrences of refrigerant, coolant or R-134a terms in EcoLogits, and zero in the ecoact-responsible-ai repository. Not modelled by Impact'IA, Watershed or SCI for AI either. Greenly is the only framework here that models it. |
| ecoact-responsible-ai does not tier data transfer | Verified in `app/seeding/network_transfer_parameters.py`: a single `fiber_fr` factor at 0.00124 kgCO₂e/GB. The inter-region / intra-region split exists only in Greenly. |
| Impact'IA operational energy vs Watershed | Watershed's 0.96 Wh/1k output tokens sits between EcoLogits' dense-70B (0.548) and MoE 37B/671B (3.316) cases. Operational energy agrees well across frameworks; embodied is where divergence lives. |

---

## 7. Three structural conflicts no framework can settle

These are not errors. They are legitimate disagreements between documents built for different purposes, and they determine what an implementation should **expose as a parameter** rather than bake in.

| Axis | Positions taken | Implication |
|------|----------------|-------------|
| **Training emissions** | Amortise into per-token (Impact'IA) · separate per-token line item (Watershed) · keep out of the consumer's score (SCI for AI) · exclude and say so (ecoact-RAI) · production-stage LCA with continual learning reported separately (L.1801) | Keep training separable and separately labelled. Never fold it into an operational per-token figure. |
| **Electricity basis** | Forbidden (ISO/IEC 21031 + SCI for AI) · required as dual reporting (Watershed, GHG Protocol) · *preferred* (L.1801 8.1.3.2 NOTE 4) · location-only in both implementations | Explicit labelled parameter. Location-based stays the default and is never replaced. A direct, unreconciled conflict between two 2025–26 standards. |
| **Attribution framing** | Marginal (Impact'IA, EcoLogits, ecoact-RAI) · average including idle and reserved capacity (Watershed, Google) | Expose the framing rather than switching. Elsworth's measured component split caps the difference at ~1.72×, not the factor of 10 often claimed. |

---

## 8. What EcoLogits has that the others lack

| Capability | EcoLogits v0.11.1 | Others |
|-----------|-------------------|--------|
| Open, tested, versioned implementation | Yes (MIT) | Impact'IA: workbook only. Watershed and SCI: none. ecoact-RAI: yes, but built on EcoLogits |
| Runtime SDK instrumentation | 7 providers | None |
| Model repository | 344 LLM + 17 video | Impact'IA: 33 models, 4 providers |
| Interval arithmetic (`RangeValue`) | Yes | None — all point estimates |
| Per-country electricity mixes | Yes (Our World in Data) | Impact'IA: world average + per-provider |
| Image / video generation | Yes | Impact'IA: explicitly deferred |
| ADPe + PE indicators | Yes | Only via ecoact-RAI, inherited |
| OpenTelemetry export | Yes | None |

---

## 9. Integration roadmap

Reordered after the workbook pass. A merge-blocking bug on an in-flight branch outranks everything except free documentation fixes, and two new items come from watching how a real consumer works around gaps in the library.

| Priority | Gap | Raised by | Implementation sketch |
|----------|-----|-----------|----------------------|
| **0 — Free** | Three stale documentation items | Verification | The curl that now double-counts GPUs; the blog naming the superseded GPU source; the Mistral comparison stale by 3.6×. All quotable, all currently wrong. |
| **1 — Bug** | ~~Prefill intercept scaled by GPU count~~ | Impact'IA workbook | **Done (`b6ada3f`).** Dropped `× gpu_required_count`, extracted `prefill_latency()`. |
| **2 — High** | Propagate embodied uncertainty as a `RangeValue` | Verification | 3.5× spread across NVIDIA 164 / ADEME 273 / ResilioDB 366.5 / Boavizta 575 for the same H100. No framework propagates it; EcoLogits already has the machinery. |
| **3 — Review** | Input-token prefill energy | Impact'IA + Watershed | `feat/prefill-energy-dag` is now correct. The remaining work is review and merge. |
| **4 — Medium** | Machine-readable boundary declaration | L.1801 + SCI for AI | Stages in/out, functional unit, electricity basis, embodied source. L.1801 clause 8.1.6 requires it; EcoLogits has all the inputs. Buys conformance with two standards at once. |
| **5 — Medium** | Additive market-based GWP | Watershed + L.1801 | Optional, never default, never replacing location-based, labelled so an SCI consumer discards it and an L.1801 practitioner prefers it. Would also unblock ecoact-RAI. |
| **6 — Medium** | kgCO₂e/MTok normalisation helper | Watershed + SCI for AI | Both use per-token intensity; EcoLogits reports per request. ecoact-RAI already hand-rolls this as `sci_per_token`. |
| **7 — Medium** | First-class cached-token handling | ecoact-RAI + Watershed | ecoact applies a 1/6 weight on one path and 0 on another for want of a library primitive. Folds into `feat/KV-cache-impacts`, currently 109 commits behind `main`. |
| **8 — Medium** | Selectable marginal vs average basis | Watershed | Optional `capacity_factor`, default `None` = current marginal behaviour. |
| **8b — Low** | Refrigerant leakage term | Greenly | The only stage in the matrix that exactly one of seven frameworks models. An optional g/MWh factor on `request_energy`, following ADEME × ARCEP, with a refrigerant selector rather than hard-coding R-134a. Small term, but it is a genuine boundary hole rather than a precision question. |
| **9 — Research** | Training as a separate line item | All five | `RangeValue` denominator 10¹⁴–10¹⁶. Urgency downgraded: correcting Watershed's inputs makes this a small term for widely deployed models, and SNCF measures a 13% median share. |
| **Rejected** | Spend Tier fallback | Watershed | Overestimates 2.5–3.6×. If a spend path is ever wanted, ecoact's pricing-inversion design is the right one — but it belongs in an inventory tool, not the library. |

### 9.1 Into BoaviztAPI

| Gap | What is needed |
|-----|---------------|
| Network equipment archetypes | A `/v1/component/network` endpoint covering firewall, router and switch. The most tractable gap — it unblocks the in-DC network term for EcoLogits *and* BoaviztAPI users. Open alternatives to ResilioDB exist (ICTFootprint, Ecoinfo). |
| Storage-array archetype | A rack-level HDD archetype complementing the existing per-disk component endpoint. |
| DRAM factor | Flagged for upstream review during embodied cross-validation. |

### 9.2 Into CodeCarbon / BoAmps

| Gap | What is needed |
|-----|---------------|
| Ground-truth validation | Use CodeCarbon to measure the self-hosted layers Impact'IA models from first principles: local embedding runs, front-end nodes, local fine-tuning. Export via BoAmps `taskStage: inference`. |
| Token metadata in BoAmps | Extend `measure_schema` with optional `input_token_count` and `output_token_count` so token-normalised comparisons are possible across reports. |

### 9.3 Explicitly leave out of EcoLogits

| Stage | Justification |
|-------|---------------|
| End-user terminal | Impact'IA, Watershed and EcoLogits independently excluded it. SCI for AI reverses this, and ecoact-RAI models it at the inventory layer — which is the right place. |
| External network (WAN) | ~4% share and outside project scope in most methodologies. Note, though, that Greenly puts public-Internet egress at ~40× inter-region intensity, so a flat factor (as in ecoact-RAI) is the wrong shape if this is ever revisited at the inventory layer. |
| Data annotation labour | <0.1% share, not hardware-related. |

---

## 10. Positioning: five layers, not five competitors

| Framework | Question it answers | Granularity | Standing |
|-----------|--------------------|-------------|----------|
| **Impact'IA** | Footprint of this AI project, end to end? | Project-year | Widest modelled coverage of the sources. Now public under CC-BY-NC-SA. Held back by ResilioDB factors that cannot be independently checked, and by inconsistencies the open release did not fix. |
| **EcoLogits** | Footprint of this request? | Per request | **The engine.** The only general-purpose implementation. Inference-only; image and audio on unmerged branches; embodied uncertainty not propagated. |
| **Watershed** | What goes in this company's Scope 3 inventory? | Reporting-entity-year | Boundary discipline, tiering, and the only concrete provider-disclosure schema. No implementation, two global constants, several unsupported citations. |
| **SCI for AI** | What makes a reported score conformant? | Intensity per functional unit | The only source with `shall`/`should`/`may`. Widest specified boundary. Ratified text thinner than the `dev` branch usually quoted; drops the stage where retraining lives. |
| **ecoact-responsible-ai** | What did this organisation's AI actually cost, this month? | Project-month | A production instance of the corporate-inventory layer, orchestrating EcoLogits and BoaviztAPI. Location-based only; training excluded; several documented modules unimplemented. |
| **Greenly (Cloud)** | What did this organisation's cloud bill cost the climate? | Reporting-entity-month, by service and country | Not an AI layer at all — the incumbent it would have to displace. Strong on billing-derived physical data, refrigerants and tiered transfer; structurally unable to see a GPU. |

**Greenly defines the alternative.** The four AI frameworks argue about how precisely to model an accelerator. Greenly is what an organisation gets *today* if it does not adopt any of them: a rigorous, well-sourced, location-based cloud inventory that resolves by service and by country, and that treats an H100 as a handful of vCPU-hours. The gap between the two is not a modelling refinement, it is a missing component.

**The most actionable finding remains a positioning problem, not an engineering one.** Watershed's Activity Tier needs per-model energy intensities it cannot supply. Impact'IA needs a per-request engine and imports EcoLogits' constants to get one. An SCI Consumer score needs something to compute O and M per token. EcoLogits does all of this and appears in the G7 catalogue of 13 initiatives — and is cited nowhere in the Watershed paper.

The previous revision argued that no one had built the corporate-inventory layer on top of EcoLogits. ecoact-responsible-ai **is** that layer, already in production, and it confirms the thesis rather than refuting it: the layer is buildable, it is being built, and the engine underneath it is EcoLogits.

---

## 11. References

| Reference | Used by |
|-----------|---------|
| Agrawal et al., 2024 — Sarathi-Serve, arXiv 2403.02310 (OSDI) | Impact'IA prefill latency; EcoLogits `feat/prefill-energy-dag` |
| Aslan et al. — storage energy intensity | ecoact-responsible-ai storage model |
| Aubakirova et al., 2025 — State of AI (OpenRouter) | Impact'IA training token estimates |
| Bistline et al., 2026 — *Estimating GHG Emissions from AI Use* (Watershed) | Watershed framework |
| d'Orgeval et al., 2026 — LCA of GenAI data centers | Impact'IA training FLOPS approach |
| Elsworth et al. — Gemini per-prompt measurement | Idle-capacity and attribution framing |
| Epoch AI, 2025 — OpenAI 2024 compute allocation | Impact'IA R&D multiplier |
| ADEME × ARCEP — European data centres; refrigerant leakage g/MWh; network transfer | Greenly cooling, refrigerants and transfer; Impact'IA switch ratio |
| Dell R740 — server LCA | Greenly compute and storage embodied basis |
| GHG Protocol — Scope 2 dual reporting; Scope 3 revision Phase 1 | Electricity basis conflict |
| Greenly, 2026 — *[Cloud] Guide Méthodologique* | Cloud boundary case (§1.5, §5.6) |
| IEA — electricity emission factors | Greenly electricity |
| Green Software Foundation — SCI for AI; ISO/IEC 21031:2024 | Conformance layer |
| Hoffmann et al., 2022 — Chinchilla scaling laws | Impact'IA training data estimation (rejected approach) |
| Hubblo — RCP ADEME building factor | Impact'IA `FE_batiment` = 0.01 |
| ITU-T L.1801, Feb 2026 (ETSI ES 204 135) | Unification spine |
| Kaplan et al., 2020 — Scaling laws | Impact'IA token-to-FLOPS relationship |
| Lees-Perasso et al., 2026 — GPU embodied impacts (ADEME, NegaOctet) | EcoLogits `GPU_EMBODIED_IMPACT_GWP` = 273 |
| Li et al. — WUE water model | EcoLogits WCF |
| Luccioni et al. — per-inference energy measurement | Watershed Activity Tier defaults |
| ML.ENERGY Leaderboard, arXiv 2505.06371 | EcoLogits GPU energy regression (α, β, γ) |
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
| SNCF Direction Numérique, 2026-09-10 — *Impact'IA vs Ecologits* | §3.5 measured ratios |
| Strubell et al., 2019 — Energy and policy considerations for NLP | Common efficiency claims |

---

*Analysis against EcoLogits `main` at commit `3d9c4e8` (v0.11.1), with branch state as of 2026-09-24. Quantitative figures produced by running `compute_llm_impacts_dag()` against those defaults, plus live BoaviztAPI queries. Impact'IA claims are checked against the open-source release (`SNCFdevelopers/ImpactIA`, commit `e946ba0`) — guide, calculator workbook and SNCF's own EcoLogits comparison. ecoact-responsible-ai is read from the local working copy at v0.1.18, commit `04ce40d`. SCI for AI clauses are cited by branch because ratification status could not be verified.*
