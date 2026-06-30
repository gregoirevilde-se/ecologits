# Environmental Impacts of Video Generation

## Introduction

The environmental impacts of a video generation request, $I_{\text{request}}$, can be divided into two components: the usage impacts, $I_{\text{request}}^{\text{u}}$, which account for energy consumption, and the embodied impacts, $I_{\text{request}}^{\text{e}}$, which account for resource extraction, hardware manufacturing, and transportation:

$$
\begin{equation*}
\begin{split}
I_{\text{request}} &= I_{\text{request}}^{\text{u}} + I_{\text{request}}^{\text{e}} \\
&= E_{\text{request}} \times F_{\text{em}} + \frac{\Delta T}{\Delta L} \times I_{\text{server}}^{\text{e}},
\end{split}
\end{equation*}
$$

where $E_{\text{request}}$ is the electricity consumption of the hardware used for the request, $F_{\text{em}}$ is the impact factor of the electricity mix, $I_{\text{server}}^{\text{e}}$ is the embodied impact of the server and its accelerators, $\Delta T$ is the generation latency, and $\Delta L$ is the hardware lifetime.


## Usage impacts

To assess the usage impacts of a video generation request, we first estimate the generation latency of the request and the power draw of the hardware configuration used to serve it. We then account for data center overhead through the Power Usage Effectiveness (PUE) and transform electricity consumption into environmental impacts using country-level electricity-mix factors.

### Modeling the generation latency

[//]: # (TODO: Add paper link)

Our latency estimation follows the approach from [Jegham et al. (2026)](#). The main idea is that video generation is mostly compute-bound, so under fixed hardware the generation time is a good proxy for the computational work of the request. In practice, we use model-specific regressions fitted from observed generation latencies, directly derived from the paper.

We denote:

- $W$: video width in pixels,
- $H$: video height in pixels,
- $F$: number of generated frames,
- $T = \frac{W \times H \times F}{1000}$: spatiotemporal volume.

As in the paper, the frame count is derived from the target duration $D$ in seconds using a fixed frame rate of 24 fps:

$$
F(D) = \lfloor 24 \times D + 1 \rfloor.
$$

We then reuse the regression from the paper to estimate the generation latency as a function of the resolution and frame count:

$$
\Delta T_{\text{est}}(W, H, F) =
\left[
n \times F \times (W \times H)^2
+ m \times T
+ m_1 \times F
+ m_2 \times (W \times H)^2
+ n_1 \times F^2
+ n_2 \times T^2
+ g
\right] \times \omega_{\text{no-audio}},
$$

where $n$, $m$, $n_1$, $m_1$, $n_2$, $m_2$, and $g$ are model-specific regression coefficients, and $\omega_{\text{no-audio}}$ is a multiplicative factor applied when a model supports audio but the request is video-only.

This regression is used to capture the main components of the generation latency:

- the linear terms account for costs that scale approximately linearly with video size,
- the quadratic terms account for attention-like costs that grow faster with resolution or length,
- the constant term captures fixed per-request overheads.

When an observed request latency $\Delta T_{\text{request}}$ is available, we cap the estimate with:

$$
\Delta T = \min \left\{ \Delta T_{\text{est}}, \Delta T_{\text{request}} \right\}.
$$

??? note "On the no-audio factor"

    In the current implementation, regressions are stored with a model-specific `non_audio_weight`.

    - If a request is generated **with audio**, we force $\omega_{\text{no-audio}} = 1$.
    - If a request is generated **without audio**, we use the calibrated model value, typically lower than 1, depending on the model.

    This assumes that removing audio reduces generation latency by a constant multiplicative factor for a given model.

### Modeling server and accelerator energy consumption

Each video model is mapped to a fixed hardware configuration. The supported configurations currently include NVIDIA DGX GPU servers and TPU servers.

[//]: # (TODO: Add paper link)

We denote by $P_{\text{server}}$ the electrical power of the full machine, including the base server and all installed accelerators. The power consumptions for each server is derived from [Jegham et al. (2026)](#). The server energy consumed during the request is:

$$
E_{\text{server}} = \frac{\Delta T}{3600} \times P_{\text{server}},
$$

with $\Delta T$ in seconds and $P_{\text{server}}$ in kW, giving $E_{\text{server}}$ in kWh.

??? info "On power intervals"

    We use a range of power values between the 2.5th and 97.5th percentiles for each hardware configuration. This interval is propagated through the energy and impact equations, which is why EcoLogits returns interval estimates rather than a single deterministic value.

There is no additional allocation term for batch size or for a fraction of installed accelerators. In other words, the current methodology attributes the whole machine power to the request once the hardware configuration has been selected.

### Modeling request energy consumption

To account for data center overheads such as cooling and electrical distribution losses, we multiply the direct server energy by the Power Usage Effectiveness (PUE):

$$
E_{\text{request}} = \text{PUE} \times E_{\text{server}}.
$$

### Modeling request usage environmental impacts

To assess the environmental impacts of the request for the usage phase, we multiply the estimated electricity consumption by the impact factor of the electricity mix, $F_{\text{em}}$, specific to the target country and time. We use data from the [Our World in Data](https://ourworldindata.org/electricity-mix) for GWP impact and from the [ADEME Base Empreinte®](https://base-empreinte.ademe.fr/) for ADPe and PE impacts. It gives us:

$$
I^\text{u}_{\text{request}} = E_{\text{request}} \times F_{\text{em}}.
$$

#### Modeling request water consumption footprint for usage phase

To assess the Water Consumption Footprint (WCF) for the usage phase we use the modeling from [Li et al. (2025)](https://arxiv.org/abs/2304.03271). It uses the Water Usage Effectiveness (WUE) of both the data center $\text{WUE}_\text{on-site}$ and of the local electricity mix $\text{WUE}_\text{off-site}$. On-site data is assessed for each provider individually, whereas off-site data is averaged from each country according to the [World Resource Institute methodology](https://www.wri.org/research/guidance-calculating-water-use-embedded-purchased-electricity). It gives us:

$$
\text{WCF}^{\text{u}}_{\text{request}} =
E_{\text{server}} \times
\left[
\text{WUE}_{\text{on-site}} + \text{PUE} \times \text{WUE}_{\text{off-site}}
\right].
$$


### Fallback for unbenchmarked models

When a model is not present in the video model registry (no empirical regression coefficients), EcoLogits falls back to the **FLOPs-based image generation methodology**. In this case:

- Energy is estimated from architecture FLOPs, denoising steps, CFG, and frame count rather than from a fitted latency regression.
- The `modality-video-flops-fallback` warning is attached to the result.
- Precision is lower than for benchmarked models; the result is returned as a `RangeValue` interval.

See [Image Generation](image_generation.md) for the full description of the FLOPs-based backend.

#### Frame attention scaling for unbenchmarked video models

When the FLOPs-based backend is used (fallback), the per-step FLOPs grow with the frame count $N_f$. Two distinct scaling regimes apply depending on architecture:

- **MLP / FFN layers** — cost scales **linearly** with the number of tokens, i.e., $\propto N_f$.
- **Full-sequence 3D attention** (used in HunyuanVideo, WAN, CogVideoX) — cost scales **quadratically**, i.e., $\propto N_f^2$, because every token attends to every other token across space *and* time.
- **Sparse / causal attention** (used in LTX-Video) — cost is closer to linear or sub-linear.

EcoLogits models this with a **mixed linear+quadratic frame scaling**:

$$
\text{frame\_scale}(N_f) = (1 - f) \cdot \frac{N_f}{N_f^{\text{default}}} + f \cdot \left(\frac{N_f}{N_f^{\text{default}}}\right)^2,
$$

where $N_f^{\text{default}}$ is the model's native clip length (from `models.json`), and $f \in [0, 1]$ is the **`frame_attn_fraction`**: the share of per-step FLOPs that come from full-sequence attention and therefore scale quadratically with frame count.

**Calibration of $f$.** For the three open video models present in both the FLOPs registry (`models.json`) and the empirical latency registry (`video_models.json`), $f$ was fitted by requiring the frame-count scaling curve of this model to match the ratio $E_{\text{PR}}(N_f) / E_{\text{PR}}(N_f^{\text{ref}})$ from the PR #240 latency-based backend, with $N_f^{\text{ref}}$ corresponding to a 2-second clip.

| Model | $N_f^{\text{default}}$ | Attention type | $f$ | Basis |
|-------|------------------------|----------------|-----|-------|
| HunyuanVideo | 129 | Full 3D attention | **0.64** | Empirically fitted |
| WAN2.1-T2V-14B / 1.3B | 81 | Full 3D attention | **0.54** | Empirically fitted |
| LTX-Video | 121 | Causal / sparse attention | **0.00** | Sub-linear; capped at 0 |
| CogVideoX-2b / 5b, Mochi-1 | — | DiT 3D attention | **0.50** | Architecture estimate |
| Closed video models | — | Unknown | **0.45–0.55** | Conservative estimate |
| Image models | — | No temporal attention | **0.00** | By definition |

!!! note "Limitation"

    The fitted $f$ values are derived from the empirical latency regressions in `video_models.json`, which are themselves modelled (latency empirical, power inferred from datasheets). Direct per-architecture FLOPs profiling is needed to replace these estimates with ground-truth attention fractions.

#### DiT / video sanity range

To cross-check whether the U-Net-derived $\eta$ is applicable to DiT video models (SD3, Flux, CogVideoX, HunyuanVideo, WAN2.1, LTX-Video), we derive implied $\eta$ values from the video model registry. For each benchmarked open model, we compute:

$$\eta_{\text{implied}} = \frac{E_{\text{GPU}}(\Delta T, P_{\text{server}})}{FLOPs_{\text{model}}(W, H, F)}$$

where $E_{\text{GPU}} = (\Delta T / 3600) \times P_{\text{server}} \times f_{\text{GPU}}$ (with $f_{\text{GPU}} \approx 0.75$ for DGX-8 and $\approx 0.85$ for single-accelerator configs), and $\Delta T$ is estimated from the per-model latency regression at $1280 \times 720$, 49 frames, 50 steps.

**Important caveat:** The power figures come from Jegham et al. "How Hungry is AI?" (arXiv:2505.09598). The `server_power` values are inferred from hardware datasheets and utilisation assumptions, not wattmeter measurements. Treating the result as ground truth would introduce circular reasoning; it is a directional sanity check only.

| Model | Hardware | $\eta_{\text{min}}$ | $\eta_{\text{mean}}$ | $\eta_{\text{max}}$ | vs. U-Net range |
|-------|----------|---------------------|----------------------|---------------------|-----------------|
| HunyuanVideo | DGX H200 (8×) | 3.27 × 10⁻¹⁸ | 4.35 × 10⁻¹⁸ | 5.56 × 10⁻¹⁸ | overlaps [core within range, p97.5 ~24% above] |
| WAN2.1-T2V-14B | DGX H200 (8×) | 3.77 × 10⁻¹⁸ | 5.01 × 10⁻¹⁸ | 6.40 × 10⁻¹⁸ | overlaps [mean ~34% above upper bound] |
| LTX-Video | single H200 | 1.72 × 10⁻¹⁸ | 2.29 × 10⁻¹⁸ | 2.93 × 10⁻¹⁸ | overlaps [entirely at lower end, mean ~39% below central] |
| **U-Net (A100 ref)** | A100 | 2.50 × 10⁻¹⁸ | 3.73 × 10⁻¹⁸ | 4.50 × 10⁻¹⁸ | *calibration reference* |

All three implied ranges overlap the U-Net calibration band $[2.5, 4.5] \times 10^{-18}$ kWh/FLOP, which confirms the current range is directionally valid for DiT video models.

## Closed and proprietary models

For closed video models the architecture and FLOPs are not disclosed. Following the [proprietary models](proprietary_models.md) approach, each closed model is seeded from the **nearest open proxy** and its FLOPs and parameter counts are stored as a wide `RangeValue` carrying the `model-arch-not-released` warning.

| Closed model | Provider | Open proxy basis |
|--------------|----------|------------------|
| Sora / Sora 2 | OpenAI | CogVideoX-5b — HunyuanVideo range |
| Veo 2 / Veo 3 | Google | CogVideoX-5b — HunyuanVideo range |
| Kling 1.6 / 2.0 | Kling | CogVideoX-5b — HunyuanVideo range |
| Runway Gen-3 / Gen-4 | Runway | CogVideoX-5b — HunyuanVideo range |
| Luma Dream Machine | Luma | CogVideoX-5b — HunyuanVideo range |

## Embodied impacts

To determine the embodied impacts of a video generation request, we need to estimate the **hardware configuration** used to host the model and its lifetime. Embodied impacts account for resource extraction (e.g., minerals and metals), manufacturing, and transportation of the hardware.

### Modeling server embodied impacts

To estimate the embodied impacts of IT hardware, we use the [BoaviztAPI](https://github.com/Boavizta/boaviztapi) tool from the non-profit organization [Boavizta](https://boavizta.org/en/). This API embeds a bottom-up multicriteria environmental impact estimation engine for IT equipment and services. We focus here on estimating the embodied impacts of a server and an accelerator.

#### Server embodied impacts without accelerators

To assess the embodied impacts of the serving systems used in the methodology, we use reference values for the base server, without accelerators, denoted as $I^{\text{e}}_{\text{server} \backslash \text{acc}}$.

The embodied environmental impacts of the base server are:

|                   | DGX H800 | DGX H200 | TPU v6e |
|-------------------|----------|----------|---------|
| GWP (kgCO2eq)     | $6000$   | $6000$   | $3550$  |
| ADPe (kgSbeq)     | $0.42$   | $0.42$   | $0.42$  |
| PE (MJ)           | $8000$   | $8000$   | $8000$  |

??? note "On TPU server impacts"

    For TPU systems, the base-server GWP value comes from [Schneider et al. (2025)](https://arxiv.org/abs/2502.01671). Since this source only reports GWP, we approximate ADPe and PE using the values of the equivalent DGX server configuration. We also add storage impacts to the base TPU server, as they are absent from the original paper.

#### Accelerator embodied impacts

We use Boavizta-based values to estimate the embodied impacts of a single accelerator, denoted as $I^{\text{e}}_{\text{acc}}$.

|                   | H800      | H200      | TPU v6e   |
|-------------------|-----------|-----------|-----------|
| GWP (kgCO2eq)     | $273$     | $364$     | $323$     |
| ADPe (kgSbeq)     | $0.00895$ | $0.00895$ | $0.00895$ |
| PE (MJ)           | $3721$    | $4906$    | $4906$    |

??? info "On accelerator embodied values"

    In the current methodology, H800 systems are used for Chinese and more broadly Asia-based providers. The H800 embodied values reuse the H100 embodied values.

??? note "On TPU accelerator impacts"

    For TPU systems, the accelerator GWP value comes from [Schneider et al. (2025)](https://arxiv.org/abs/2502.01671). Since this source only reports GWP, we approximate ADPe and PE using the values of the equivalent DGX accelerator configuration.

#### Complete server embodied impacts

For the supported hardware configurations, we consider systems with $N_{\text{acc}} = 8$ accelerators. The complete embodied impacts of the serving system are then:

$$
I^{\text{e}}_{\text{server}} =
I^{\text{e}}_{\text{server} \backslash \text{acc}} + N_{\text{acc}} \times I^{\text{e}}_{\text{acc}}.
$$

### Modeling request embodied environmental impacts

To allocate the server embodied impacts to one request, we use an allocation based on the hardware utilization factor, $\frac{\Delta T}{\Delta L}$. In this case, $\Delta L$ represents the lifetime of the server and accelerator, which we fix at 3 years:

$$
I^{\text{e}}_{\text{request}} =
\frac{\Delta T}{\Delta L} \times I^{\text{e}}_{\text{server}}.
$$

!!! warning "Water consumption (WCF) is not modeled for the embodied phase due to a lack of data."


## Supplemental material

### Data center configuration

We use provider-level assumptions for the default **deployment location**, **PUE**, and **WUE** used in video generation impact estimates. These values are used when no request-specific data center location, PUE, or WUE is provided.

| AI Provider | Location | PUE         | WUE          |
|-------------|----------|-------------|--------------|
| ByteDance   | SGP      | 1.20        | 0.50         |
| Google      | USA      | 1.09        | 0.999        |
| Kling AI    | SGP      | 1.20        | 0.50         |
| OpenAI      | USA      | 1.20        | 0.569        |
| Runway      | USA      | 1.09 - 1.14 | 0.13 - 0.999 |


## References

[//]: # (TODO: add paper link)

- [Jegham et al. (2026)](#) for video generation latency and power consumption.
- [Schneider et al. (2025)](https://arxiv.org/abs/2502.01671) for TPU embodied GWP values.
- [Boavizta](https://boavizta.org/) and [BoaviztAPI](https://github.com/Boavizta/boaviztapi) for embodied impacts of the modeled hardware configurations.
- [Our World in Data](https://ourworldindata.org/), [ADEME Base Empreinte®](https://base-empreinte.ademe.fr/), and [World Resource Institute](https://www.wri.org/) for electricity-mix and water-use factors.
