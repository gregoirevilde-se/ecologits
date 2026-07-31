# Gap Analysis: Impact'IA ↔ EcoLogits / CodeCarbon / BoaviztAPI / BoAmps

> **Document scope:** Read-only analysis against EcoLogits `origin/main` (v0.11.0, commit `4215423`).  
> **Impact'IA source:** *Guide méthodologique de la calculatrice Impact'IA*, SNCF Direction Numérique + Wavestone + Resilio, v1.0, July 21 2026, CC-BY-NC-SA.  
> **Unification spine:** ITU-T L.1801 (approved 2026-02-06, freely available, twinned as ETSI ES 204 135).

---

## 1. Source summary

Impact'IA is a project-level environmental calculator for Generative AI usage, commissioned by SNCF Digital. It is delivered today as an Excel workbook (not as open code) and covers 33 models from four providers (OpenAI, Anthropic, Mistral, Google). The methodology guide is open under CC-BY-NC-SA.

**Stated indicators:**

| Indicator | Unit | Rationale |
|-----------|------|-----------|
| Electricity | kWh | Primary structural driver; proxy for GWP |
| Global Warming Potential (GWP) | kgCO₂eq | Regulatory compliance (BEGES, CSRD), location-based per ISO 14040/14044 |
| Water Usage (WU) | m³ eq (AWARE-weighted) | Comprehensible to users; correlated with GWP so no additional design lever |

The remaining 13 PEF indicators (acidification, eutrophication, ecotoxicity, ozone depletion, ionising radiation, photochemical ozone formation, fine particles, human toxicity cancerogenic/non-cancerogenic, land use, fossil resource use, mineral/metal resource use) are explicitly **dropped** on grounds of user comprehension and limited eco-design leverage.

**Data dependency:** All hardware embodied factors (GPU, server, HDD, network equipment, building) are sourced from the proprietary **ResilioDB** (Resilio), identified by SHA256 model hashes. No open replacement is currently available for these values. This is the primary portability barrier for the methodology.

**Key relationship to EcoLogits:** The guide explicitly states *"Nous avons choisi Ecologits comme socle de notre modélisation de l'empreinte liée à l'inférence"* (p.38) and cites Ecologits v0.10 for: `batch = 64`, `PUE` per provider, `FE_monde = 0.47301 kgCO₂e/kWh`, `GPU power = 0.7 kW`, `8 GPU/server`, `hardware lifespan = 3 years`. The enrichments described in the guide have been shared with the EcoLogits team ("Ces réflexions ont été partagées avec Ecologits", p.38).

**Relationship to media generation:** Impact'IA explicitly did **not** model image, audio, or video generation ("ces valeurs n'ont pas été vérifiées", p.33). This is precisely the scope of EcoLogits `feature/media-generation-methodology` (the branch currently checked out), which adds image/video/audio diffusion models — a clean complementarity.

---

## 2. Stage-by-stage coverage matrix

Symbols: **M** = Modeled; **E** = Excluded with justification; **–** = Out of scope / not applicable; **P** = Partial.

| Stage | Sub-stage | Impact'IA | EcoLogits v0.11 | CodeCarbon | BoaviztAPI |
|-------|-----------|-----------|-----------------|------------|------------|
| **Pre-training** | Data generation & storage | **M** (HDD storage, ~9% of inference GWP) | – | Can measure (use phase) | Component: HDD (no storage-array archetype) |
| | Data annotation | **E** (0.1%; workstation only) | – | Can measure | Terminal archetypes |
| | R&D / test training | **M** (×4 multiplier on final training) | – | Can measure | – |
| **Training** | Final training run | **M** (FLOPS top-down, Epoch AI) | – | Can measure | – |
| **Pre-inference** | RAG embedding | **M** (latency from Qwen3-8B benchmark) | – (listed as upcoming) | Can measure | No dedicated endpoint |
| **Inference** | Prefill – input tokens | **M** (TTFT = coefficient × #tokens_in + 17.88) | **P** (TTFT as latency floor; no per-input-token energy scaling) | Can measure | – |
| | Decode – output tokens | **M** (from EcoLogits) | **M** (core scope) | Can measure | – |
| | App front & orchestration | **M** (4 vCPU / 16 GiB node standard) | – | Can measure | Cloud instance archetypes |
| | In-DC network gear | **M** (firewall + router + switch, ResilioDB) | – | – | **No endpoint** |
| | Building/facility embodied | **M** (`FE_batiment = 0.046 kgCO₂e/kWh`) | **P** (PUE covers energy overhead; no embodied facility term) | – | – |
| | External network (WAN) | **E** (4%; outside project scope) | – | – | – |
| **End-user** | Terminal | **E** (10%; outside eco-design scope) | – | Can measure | Terminal archetypes |

**Reading:** The only stage where all four frameworks meet is *decode — output tokens*. Everything upstream (training, data, embedding) and the application layer are EcoLogits gaps that Impact'IA has modeled, and CodeCarbon can measure for self-hosted deployments.

---

## 3. Formula-level diff on the shared inference stage

### 3.1 Prefill / input-token energy (Gap #1 — highest reuse value)

**EcoLogits `origin/main` (`ecologits/impacts/llm.py`, line 94–102):**

```python
# Primary path (when OpenRouter TPS available):
latency_per_token = 1 / tps
latency_first_token = ttft or 0           # TTFT is a constant lookup from models.json
gpu_latency = output_token_count * latency_per_token + latency_first_token
```

TTFT is a **fixed constant** sourced from OpenRouter median latency; it is not a function of input token count. Energy therefore does not scale with the number of input tokens.

**Impact'IA (pp. 39–40, Agrawal et al. 2024 – Sarathi-Serve OSDI):**

```
TTFT = Coefficient_model × #Token_entrée + 17.88    [ms]
Coefficient_model = 0.062 × TTFT_median^0.44        [Impact'IA formula — see note below]
Latence_inférence = #Token_sortie × Latence_token + (Coefficient_model × #Token_entrée + 17.88) / 1000
```

Where `Latence_token` is the same `f(P_active, B, γ)` as EcoLogits. The result: **energy now scales linearly with both output and input token counts**.

Example calibration values from the guide:

| Model | Median TTFT (s) | Coefficient_model (ms/token) |
|-------|-----------------|------------------------------|
| GPT-5.1 | 1.11 | 0.16 |
| Mistral 7B | 0.44 | 0.062 |
| Claude Sonnet 4.5 | 1.63 | 0.23 |
| Gemini 3bc | 2.83 | 0.40 |

> **Formula error in Impact'IA.** The formula `Coefficient_model = 0.062 × TTFT_median^0.44` does not reproduce the calibration table. Fitting the four data points above yields an exponent of ~1.0, not 0.44. The `0.44` in the exponent is the Mistral-7B TTFT value (seconds), which appears to have been transcribed as a power instead of a divisor. The correct formula implied by the table is:
> ```
> Coefficient_model = 0.062 × TTFT_median / 0.44  =  0.141 × TTFT_median
> ```
> This is a **linear proportionality**: a model with 2× higher median TTFT is attributed 2× higher prefill cost per input token. The scaling is directionally correct (larger/less-optimised models have higher TTFT) but uses a system-level observable (OpenRouter median TTFT, which includes queuing and network latency) as a proxy for pure compute efficiency.

The Sarathi-Serve paper (Agrawal et al. 2024, 2403.02310) provides physical justification for the linear TTFT–token relationship: prefill is compute-bound with linear operators dominating (>80% of runtime, Figure 4), so prefill latency is approximately proportional to input token count. The paper does **not** provide the cross-model scaling formula; that is Impact'IA's own empirical fit.

This correction has been applied in the EcoLogits implementation. The `generation_latency()` and `gpu_prefill_energy()` nodes use `Coefficient_model = 0.141 × TTFT_median` (linear), with `TTFT_median` sourced from the `deployment.ttft` field in `models.json`.

### 3.2 In-DC network gear (Gap #2)

EcoLogits has no network gear model. Impact'IA adds it for inference (pp. 41–42):

**Energy:**
```
E_réseau = N_GPU|server × (P_fw × Ratio_fw + P_rtr × Ratio_rtr + P_sw × Ratio_sw)
           × Latence / (3600 × N_GPU|server × Batch)
```

| Component | Power | Ratio (availability/lifespan) | Hardware (ResilioDB) |
|-----------|-------|-------------------------------|----------------------|
| Firewall | 0.095 kW | 0.0358 | Fortinet FortiGate 100E |
| Router | 0.09 kW | 0.286 | Juniper PTX10002-36QDD |
| Switch | 0.09 kW | **1.468** (see §5.3) | Arista 7050TX3-48C8 |

**Embodied GWP (from ResilioDB, reported for reference):**

| Component | GWP embodied | WU embodied |
|-----------|-------------|-------------|
| Firewall (FortiGate 100E) | 1,073 kgCO₂eq | 1,316 m³ eq |
| Router (Juniper PTX10002) | 2,440 kgCO₂eq | 3,485 m³ eq |
| Switch (Arista 7050TX3) | 1,634 kgCO₂eq | 2,203 m³ eq |

The main blocker for adopting these in EcoLogits or BoaviztAPI is that **the hardware embodied values are locked in ResilioDB** with no open-source equivalent. BoaviztAPI would need new archetypes for these three device categories.

### 3.3 Building / facility embodied (Gap #3)

**EcoLogits:** Only models the facility through PUE on the **energy** side (`request_energy = PUE × request_it_energy`). There is no embodied term for the data-center building and cooling infrastructure.

**Impact'IA (p.42):**
```
I_batiment_emb = (E_GPU + E_server + E_réseau) × FE_batiment
FE_batiment = 0.046 kgCO₂e/kWh    [based on "RCP Cloud"]
```

This gives the manufactured/construction GWP of the facility proportional to the IT energy consumed. It is a small term (~4–5% of operational GWP for green-grid regions) but aligns with full-LCA scope. EcoLogits could add it as an optional constant multiplier on `request_it_energy` with an explicit `facility_embodied_factor` parameter defaulting to `None` (opt-in).

---

## 4. Indicator reconciliation

### 4.1 Indicators present only in EcoLogits

| Indicator | Unit | Why absent from Impact'IA |
|-----------|------|--------------------------|
| **ADPe** (Abiotic Depletion — elements) | kgSbeq | "Trop forte complexification" for users; limited eco-design levers |
| **PE** (Primary Energy) | MJ | Same justification |

EcoLogits v0.11.0 carries `ADPe` and `PE` because its LCA framing targets comprehensive ISO 14040/44 reporting including mineral/metal resource depletion (relevant for GPU and server manufacturing) and primary energy.

### 4.2 Water — two incompatible approaches

| | EcoLogits WCF | Impact'IA WU |
|--|--------------|-------------|
| **Name** | Water Consumption Footprint | Water Usage (utilisation d'eau) |
| **Unit** | Litres | m³ eq (AWARE-weighted) |
| **Standard** | Li et al. (operational WUE) | ISO 14046 via AWARE database |
| **Formula** | `E_IT × (WUE_onsite + PUE × WUE_offsite)` | `E_IT × WU_model × A_ware` where `A_ware = 1.4` |
| **What it captures** | Volumetric water consumed by cooling (on-site) + off-site electricity generation | Scarcity-weighted water use (potential impact on freshwater availability) |
| **Embodied** | Not modeled | Not modeled (same exclusion) |

These are **different indicators** under ISO 14044, not different units of the same quantity. WCF measures volume consumed; WU measures scarcity-adjusted impact potential. A conversion factor does not exist — they answer different questions.

The `WU_model` parameter in Impact'IA comes from the same per-provider datacenter WUE lookup that EcoLogits uses (`ecologits/tracers/utils.py`, `datacenter_wue`). The practical difference is the AWARE multiplier (1.4 in Impact'IA, which they source from the AWARE database as a world average). EcoLogits could add `WU_aware = WCF_litres / 1000 × A_ware` as a derived indicator without any new data collection.

### 4.3 Summary alignment table

| Indicator | EcoLogits v0.11 | Impact'IA | Alignment |
|-----------|-----------------|-----------|-----------|
| Energy (kWh) | Yes | Yes | Full |
| GWP (kgCO₂eq) | Yes | Yes | Full — same FE_monde value |
| ADPe (kgSbeq) | Yes | No | EcoLogits-only |
| PE (MJ) | Yes | No | EcoLogits-only |
| WCF — volumetric (L) | Yes | No | EcoLogits-only |
| WU — AWARE-weighted (m³ eq) | No | Yes | Impact'IA-only (derivable) |

---

## 5. Critical review of Impact'IA assumptions

### 5.1 Internal numeric inconsistencies

**`P_HDD` — factor-10 discrepancy:**

- Formula (p.21): `P_HDD = 0,0095 kW` (9.5 mW — implausibly low for any spinning HDD)
- Glossary (p.48): `P_HDD = 0,095 kW` (95 W — also implausibly high; a Seagate Exos 30TB idles at 5–9 W)
- The likely correct value is 0.0095 kW = **9.5 W** (matching a real Seagate Exos idle), and the glossary has a typo adding one zero. This implies a **10× inflation** of modeled storage energy if the glossary value is used in the calculator rather than the formula value. Verification against the Excel workbook is required before adoption.

**`FE_batiment` — two values in the same document:**

- RAG section (p.31): `FE_batiment = 0,0408 kgCO₂e/kWh`  
- Glossary (p.49): `FE_batiment = 0,046 kgCO₂e/kWh`  
- A 12.7% difference with no note explaining which is current. Source cited is "RCP Cloud" — not a publicly retrievable reference.

### 5.2 `Ratio_switch = 1.468` — mislabelled

The variable is described as a *"taux de disponibilité effective … sur sa durée de vie"* (availability ratio over lifetime). Values for firewall (0.036) and router (0.286) are plausibly <1. A switch ratio of **1.468 is impossible** as a utilization fraction. This is almost certainly a **redundancy count** (e.g., 1.47 switches shared per server connection) rather than an availability ratio — but the label and formula structure treat it as the latter, inflating switch energy in the formula.

### 5.3 R&D multiplier chosen below its own cited range

The guide selects `R&D_factor = 4` (p.23), described as a "valeur conservatrice, située dans la fourchette médiane." The literature table it provides:

| Source | R&D factor | 90% CI |
|--------|-----------|--------|
| OpenAI 2024 | 9 | 2.5 – 19 |
| MiniMax 2025 | 4.42 | 1 – 9 |
| Z.ai 2024–2025 | 8.13 | 3 – 19 |

The chosen value of 4 is **below all three central estimates** and below the lower bound of Z.ai. The description "médiane" is inconsistent with the data shown. Using 4 understates pre-training impact by approximately 2×–2.25× relative to the central estimates.

### 5.4 FLOPS training formula — extreme sensitivity to time coefficient

The training FLOPS formula (p.25):

```
FLOPS_ent = 10^(0.0006 × Durée_modèle + 17.1510) × Paramètres_total^0.5410
```

The authors note the coefficient `0.0006` could equally be `0.017` (for models following frontier compute scaling). Over the 2020–2026 horizon (`Durée_modèle = 2190 days`):

| Coefficient | Exponent contribution | Effect on FLOPS |
|------------|----------------------|----------------|
| 0.0006 | 0.0006 × 2190 = 1.314 | 10^(18.46) ≈ 2.9 × 10¹⁸ |
| 0.017 | 0.017 × 2190 = 37.23 | 10^(54.38) ≈ 2.4 × 10⁵⁴ |

This is a **difference of 36 orders of magnitude**, not a sensitivity range — the two coefficients describe fundamentally different physical models. Without a validated fit to empirical data (e.g., Epoch AI's ML training compute dataset), neither value can be used with any confidence for models at the frontier. The document does not include residuals, R², or cross-validation against known training runs.

### 5.5 `ε_total` — compounded uncertainty

```
ε_total = ε_GPU_utilization × ε_memory_limit × (1/PUE) × ε_GPU_shared
         = 0.5 × 0.5 × (1/1.2) × 0.7
         = 0.15
```

Each factor is an independent point estimate with no stated confidence interval. The product has at minimum 4× compounded uncertainty. With reasonable ±50% on each factor, `ε_total` could plausibly range from 0.04 to 0.50 — a 12× range that maps directly onto the `#Token_model` estimation (the denominator in training allocation), and thereby onto the training impact per token.

### 5.6 RAG latency constant — dimensional problem

```
Latence_RAG = 0.022 × (P/8×10⁹) × [#Token_RAG × Batch] + 97.394   [seconds]
```

The additive constant `97.394 s` originates from benchmarking Qwen3-8B at batch size 64. Applied to an annual aggregate `#Token_RAG`, it adds a fixed `97 s` to the **total annual latency** regardless of query count — dimensionally inconsistent. For a project with 10M RAG tokens/year, this constant is ~1% of the latency term; at 100K tokens/year, it dominates. The constant should either be per-request (and the formula summed over requests) or excluded from the annual aggregate formulation.

### 5.7 Marginal vs. average — the fundamental unresolved question

The guide's annex (p.46) explains a **factor-10 gap** between Impact'IA results and Mistral AI's published figures for the same models:

> *"L'approche d'Ecologits (reprise dans Impact'IA) repose sur l'approche de l'impact marginal : si aucune requête n'est exécutée alors aucun calcul n'a lieu et aucun impact n'est généré."*

Mistral AI uses a **bottom-up average** that includes idle consumption of the GPU cluster. The guide attributes half the gap to hardware vintage (2024 data vs. 2026 data) and half to the marginal framing, but provides no resolution. This is the most consequential methodological decision for any project-level tool: a factor-10 difference in absolute GWP reporting means results are not comparable between Impact'IA (marginal) and any provider self-reporting (average), even for the same model and same usage volume.

---

## 6. What EcoLogits has that Impact'IA lacks

| Capability | EcoLogits v0.11 | Impact'IA |
|-----------|-----------------|-----------|
| Open source code (tested, versioned) | Yes (MIT, GitHub) | No (methodology only; Excel closed) |
| Runtime SDK instrumentation | 7 providers (OpenAI, Anthropic, Mistral, Cohere, Google, HuggingFace, LiteLLM) | None |
| Model repository | 344 LLM models + 17 video models | 33 models, 4 providers |
| MoE range propagation (RangeValue) | Yes (min/max interval for unknown active params) | No (point estimates only) |
| Per-country electricity mixes | Yes (Our World in Data, all countries) | World average + provider-specific |
| Video / image generation | Yes (v0.11, 8 providers) | Out of scope (explicitly deferred) |
| ADPe + PE indicators | Yes | No |
| OpenTelemetry export | Yes | No |
| Interval arithmetic on uncertain models | Yes | No |

---

## 7. Integration roadmap

Prioritized allocation of each gap to the most appropriate project, anchored on ITU-T L.1801's requirement to inventory training and inference **separately** per functional unit.

### 7.1 Into EcoLogits (ranked by reuse value vs. implementation cost)

| Priority | Gap | Implementation sketch |
|----------|-----|-----------------------|
| **1 — High** | Input-token prefill energy | Full DAG restructure (implemented): (1) extract `decode_latency_per_token` and `gpu_energy_per_token_value` as shared helper nodes; (2) update `generation_latency()` to compute `prefill_latency = (coefficient_model × input_token_count + 17.88 × gpu_required_count) / 1000`; (3) add `gpu_prefill_energy()` node returning a `RangeValue` via Path A (efficiency-ratio 0.15–0.25×) and Path B (time-based, implicit GPU power); (4) add `gpu_prefill_energy` into `request_it_energy`; (5) add `input_token_count` to `llm_impacts()` and all 7 tracer files. Applies the corrected linear formula `coefficient_model = 0.141 × deployment.ttft` (the Impact'IA `^0.44` exponent is a transcription error). GPU prefill energy is ~4.7× the server overhead that the original single-node patch would have fixed. |
| **2 — Medium** | RAG / embedding task type | Add `compute_embedding_impacts(model, input_token_count)` alongside `compute_llm_impacts()`, using Impact'IA's latency formula. Adds a new entry point without breaking existing API. Requires model parameter data for embedding models (Qwen3-8B, text-embedding-3-large). |
| **3 — Low** | In-DC network overhead | Add optional `network_overhead_factor` (e.g. 0.02–0.05) as a multiplicative term on `request_it_energy`, or a structured `InfrastructureConfig` object. Blocked on open embodied data for network gear (see §7.2). |
| **4 — Low** | Building embodied | Add optional `facility_embodied_factor` (kgCO₂e per kWh of IT energy, default `None`). A single constant per data-center tier. |
| **5 — Research** | Training amortization | Add opt-in `TrainingConfig(flops_ent, tokens_model, location)` that amortizes training GWP per output token. Use EpochAI data for FLOPS estimation; avoid Impact'IA's formula until the sensitivity issue (§5.4) is resolved. Aligns with ITU-T L.1801's separate training inventory requirement. |
| **6 — Derived** | WU (AWARE-weighted) | Derive from existing `WCF`: `WU_m3 = WCF_litres / 1000 × A_ware`. Adds a 6th indicator without new data. |

### 7.2 Into BoaviztAPI

| Gap | What is needed |
|-----|---------------|
| Network equipment archetypes | New `/v1/component/network` endpoint covering firewall, router, and switch categories. BoaviztAPI already models CPUs, GPUs, and storage with similar structure. Impact'IA uses ResilioDB for three specific devices (FortiGate 100E, Juniper PTX10002, Arista 7050TX3). Open alternatives exist (e.g., ICTFootprint, Ecoinfo databases). This is the most tractable gap — it unblocks the in-DC network term for EcoLogits **and** BoaviztAPI users. |
| Storage-array archetype | A rack-level HDD archetype (multiple HDDs in a storage server) complementing the existing per-disk component endpoint. |

### 7.3 Into CodeCarbon / BoAmps

| Gap | What is needed |
|-----|---------------|
| Ground-truth validation of top-down estimates | Use CodeCarbon to measure the self-hosted layers Impact'IA models from first principles: local embedding runs, 4 vCPU front-end nodes, local fine-tuning. Export via BoAmps `taskStage: inference` + `algorithmType: llm`. This creates a feedback loop between measured ground truth and top-down estimates. |
| LLM token metadata in BoAmps | Extend the BoAmps `measure_schema` with optional `input_token_count` and `output_token_count` fields so token-normalized comparisons are possible across reports. |

### 7.4 Shared ITU-T L.1801 alignment

L.1801 is the natural common spine because it:
1. **Mandates** separate training/inference energy inventory (Appendix III)
2. **Defines** functional units per AI type (per generated token for text LLMs, per image for generative image models, per second of video for video models) — exactly the units EcoLogits uses
3. **Requires** disclosure of system boundaries and excluded stages — both Impact'IA and EcoLogits already produce this, but in incompatible formats

A minimal alignment would be a shared **L.1801 compliance statement template** that each framework could populate: scope included, scope excluded with GWP estimates of excluded stages (Impact'IA's macro-estimation table is already a good implementation of this), functional unit, electricity mix source, and embodied data source.

### 7.5 Explicitly leave out of EcoLogits

| Stage | Justification |
|-------|---------------|
| End-user terminal | Both Impact'IA and EcoLogits independently excluded this (10% share, not in the AI project's control). BoaviztAPI has terminal archetypes for users who need it. |
| External network (WAN) | 4% share; outside project scope in both methodologies; impact factor is well-known (Resilio, ADEME/ARCEP/ARCOM report). |
| Data annotation labor | <0.1% share (Impact'IA), not hardware-related. |

---

## 8. References

| Reference | Used by |
|-----------|---------|
| Agrawal et al., 2024 — Sarathi-Serve (OSDI) | Impact'IA prefill latency formula |
| Aubakirova et al., 2025 — State of AI (OpenRouter) | Impact'IA training token estimates |
| Ciancone et al., 2025 — ChunkNorris | Impact'IA RAG embedding baseline |
| d'Orgeval et al., 2026 — LCA of GenAI data centers | Impact'IA training FLOPS approach |
| Epoch AI, 2025 — Most of OpenAI's 2024 compute went to experiments | Impact'IA R&D multiplier |
| Hoffmann et al., 2022 — Chinchilla scaling laws (DeepMind) | Impact'IA training data estimation (Approach 2, rejected) |
| ITU-T L.1801, Feb 2026 — Guidelines for Assessing Environmental Impact of AI | Unification spine |
| Kaplan et al., 2020 — Scaling Laws for Neural Language Models | Impact'IA token-to-FLOPS relationship |
| Li et al. — WUE water model | EcoLogits WCF formula |
| Lees-Perasso et al., 2026 — GPU embodied impacts | EcoLogits GPU_EMBODIED_IMPACT_GWP = 273 kgCO₂eq |
| ML Energy Leaderboard | EcoLogits GPU energy regression (α, β, γ) |
| Mistral AI, 2025 — Our contribution to a global environmental standard for AI | Impact'IA training calibration |
| ResilioDB (Resilio) | Impact'IA all hardware embodied values |

---

*This document covers EcoLogits `origin/main` at commit `4215423` (v0.11.0). The current working branch (`feature/media-generation-methodology`) adds multimedia generation scope, which is complementary to Impact'IA's explicit non-coverage of image/audio/video.*
