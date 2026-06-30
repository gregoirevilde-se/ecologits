# Environmental Impacts of Audio Generation

## Introduction

This methodology describes how EcoLogits estimates the environmental impacts of **audio diffusion models** — text-to-audio (`txt2audio`) and audio-to-audio editing (`audio2audio`). Like [Image Generation](image_generation.md), the energy model is FLOPs-based: GPU energy scales linearly with total pipeline FLOPs, using an audio-specific GPU efficiency constant $\eta_{\text{audio}}$ calibrated from **directly measured** CodeCarbon/NVML GPU energy data.

The shared LLM infrastructure (PUE, WCF, embodied impacts, `RangeValue` propagation) is reused unchanged. The audio-specific parts are:

1. **Duration scaling** — audio duration replaces spatial resolution as the temporal extent driver.
2. **Audio pipeline overhead** — a vocoder (HiFi-GAN or similar) for mel-spectrogram models adds extra FLOPs on top of the standard text-encode + decoder overhead.
3. **Audio η calibration** — derived from measured GPU energy on a real NVIDIA A40 for 7 open TTA diffusion models.

## Why duration, not resolution

Image diffusion models parameterize compute via `width × height` (pixel resolution). Audio diffusion models do not produce pixels; they produce waveforms. The equivalent parameter is the **output duration** $D$ (seconds). The latent sequence length $L$ scales with duration:

$$L = \frac{D \times f_s}{C_{\text{enc}}},$$

where $f_s$ is the sample rate and $C_{\text{enc}}$ is the encoder compression ratio. For the 7 open models benchmarked in Passoni et al. (arXiv:2505.07615), this works out to $L \approx 21.5$ tokens/second regardless of architecture (both mel-spectrogram U-Nets at 22 050 Hz / 256-hop / 4× VAE and Stable Audio Open's latent diffusion at 44 100 Hz / 2048-hop).

## Architecture taxonomy

| Architecture | Models | Latent type | Vocoder? | Duration scaling |
|--------------|--------|-------------|---------|-----------------|
| Conv U-Net mel | AudioLDM, AudioLDM2, Tango, Tango2, Make-an-Audio × 2 | Mel-spectrogram latent | Yes (HiFi-GAN) | Linear (f = 0) |
| DiT latent | Stable Audio Open | Continuous waveform latent | No (direct decode) | Linear + quadratic (f ≈ 0.3) |

**Conv U-Net mel models** (5/7 models): the U-Net operates on a 2D latent grid (time × frequency) derived from a mel-spectrogram. A HiFi-GAN vocoder converts mel features to raw waveforms. FLOPs scale approximately linearly with sequence length; no cross-token full-sequence attention exists at the U-Net level (sparse or local attention only).

**DiT latent models** (Stable Audio Open): a transformer-based denoiser applies full self-attention over the entire latent sequence. FLOPs scale between linear (MLP/FFN) and quadratic (attention) with sequence length, analogously to the video DiT `frame_attn_fraction` formulation. Since only a single duration (10 s) is available in the calibration data, the `duration_attn_fraction` for Stable Audio Open is **estimated** (≈ 0.3) rather than empirically fitted.

## FLOPs model and pipeline overhead

The shared energy equation from [Image Generation](image_generation.md) applies directly, with duration mapped onto the frame-scaling slots:

$$
E_{\text{GPU}} = \eta_{\text{audio}} \times \varphi_{\text{audio}} \times T \times 2^{[\text{cfg}]} \times F_{\text{step}} \times \text{dur\_scale}(D),
$$

where $\text{dur\_scale}(D)$ is the mixed linear+quadratic duration scaling:

$$
\text{dur\_scale}(D) = (1 - f) \cdot \frac{D}{D_{\text{default}}} + f \cdot \left(\frac{D}{D_{\text{default}}}\right)^2.
$$

### Pipeline overhead $\varphi_{\text{audio}}$

| Model type | φ | Components |
|------------|---|-----------|
| Conv U-Net mel (AudioLDM, Tango, …) | **1.20** | Text encode (CLAP / T5, 1 pass) + VAE decode (1 pass) + HiFi-GAN vocoder (1 pass, ~10% of denoising FLOPs) |
| DiT latent (Stable Audio Open) | **1.10** | Text encode (T5, 1 pass) + autoencoder decode (1 pass); no separate vocoder |

The central default `AUDIO_PIPELINE_OVERHEAD_FACTOR = 1.15` is used when no per-model override is present.

### Duration scaling caveat

!!! warning "Duration scaling is uncalibrated"

    The calibration dataset (Passoni et al., arXiv:2505.07615) measures all models at a **single duration: 10 seconds**. There is therefore no empirical fit for `duration_attn_fraction` analogous to the video `frame_attn_fraction` calibration. The values stored in `models.json` (`duration_attn_fraction = 0.0` for U-Net mel, `0.3` for Stable Audio Open DiT) are **architecture estimates, not fitted values**.

    For requests at the default 10-second duration, the scaling factor equals 1.0 and no approximation error is introduced. For non-default durations, the linear scaling is exact for conv U-Net mel models and approximate for DiT models. Energy estimates at durations far from 10 s should be treated as rough order-of-magnitude bounds.

## Audio η calibration

### Measured data source

Passoni, Ronchini, Comanducci, Serizel, Antonacci — *"Diffused Responsibility: Analyzing the Energy Consumption of Generative Text-to-Audio Diffusion Models"*, WASPAA 2025 ([arXiv:2505.07615](https://arxiv.org/abs/2505.07615)). Public dataset/code: [github.com/rickgiantsteps/audiodiffusion-energy-consumption](https://github.com/rickgiantsteps/audiodiffusion-energy-consumption).

The paper measured **real GPU energy** using CodeCarbon/NVML for 7 models on a single **NVIDIA A40** at a fixed 10-second clip, sweeping inference steps (10, 25, 50, 100, 150, 200) over 5 runs per configuration.

### Step-linearity validation

The ratio of GPU energy at 200 steps to 100 steps:

| Model | E_GPU(100 steps) [kWh] | Ratio 200/100 |
|-------|------------------------|---------------|
| AudioLDM | 1.04e-4 | **1.94** ✓ |
| AudioLDM2 | 2.06e-4 | **1.99** ✓ |
| Make-an-Audio | 1.83e-4 | **1.93** ✓ |
| Make-an-Audio-2 | 1.94e-4 | **1.91** ✓ |
| Stable Audio Open | 6.68e-4 | **1.99** ✓ |
| Tango | 9.85e-4 | **2.00** ✓ |
| Tango2 | 9.84e-4 | **2.00** ✓ |

Step-linearity holds across all 7 models (ratio 1.91–2.00), confirming the `effective_steps` model. The slight sub-2 ratios at lower step counts are consistent with a small fixed pipeline overhead (text-encode, VAE decode) that does not scale with step count.

### Implied η per model

Using $F_{\text{step}} = 2 \times P \times L_{\text{latent}}$ with $L_{\text{latent}}(10\text{s}) = 215$ tokens, $\varphi = 1.20$ (mel) / $1.10$ (DiT), CFG double-pass (×2), 100 steps:

| Model | P (total) | Architecture | φ | E_GPU(100 steps) [kWh] | Implied η [kWh/FLOP] |
|-------|-----------|-------------|---|------------------------|---------------------|
| AudioLDM | 421 M | U-Net mel | 1.20 | 1.04e-4 | **2.40e-18** |
| AudioLDM2 | 1.1 B | U-Net mel | 1.20 | 2.06e-4 | **1.81e-18** |
| Make-an-Audio | 453 M | U-Net mel | 1.20 | 1.83e-4 | **3.91e-18** |
| Make-an-Audio-2 | 937 M | U-Net mel | 1.20 | 1.94e-4 | **2.00e-18** |
| Stable Audio Open | 1.21 B | DiT latent | 1.10 | 6.68e-4 | **5.81e-18** |
| Tango | 1.2 B | U-Net mel | 1.20 | 9.85e-4 | **7.94e-18** |
| Tango2 | 1.2 B | U-Net mel | 1.20 | 9.84e-4 | **7.94e-18** |

**Derived range:** `GPU_EFFICIENCY_KWH_PER_FLOP_AUDIO = RangeValue(min=1.5e-18, max=8.5e-18)`.

The lower bound (1.5e-18) sits slightly below AudioLDM2 (most efficient); the upper bound (8.5e-18) sits slightly above Tango/Tango2 (least efficient). The range is wider than the image/video band [1.7, 5.5]e-18 because:

1. The NVIDIA A40 is ~2× less FLOP/W-efficient than the A100 used for image calibration (expected upper shift).
2. The FLOPs formula $2 \times P \times L$ is a transformer approximation; conv-U-Net mel FLOPs are harder to estimate precisely (5 of 7 models), and that uncertainty is absorbed into the range width.

### Calibration comparison

Predicted GPU energy range vs. measured (at 100 steps, 10 s audio), using `RangeValue(1.5e-18, 8.5e-18)`:

| Model | Measured [kWh] | Predicted low [kWh] | Predicted high [kWh] | In range? |
|-------|----------------|---------------------|----------------------|-----------|
| AudioLDM | 1.04e-4 | 0.65e-4 | 3.69e-4 | ✓ |
| AudioLDM2 | 2.06e-4 | 1.71e-4 | 9.67e-4 | ✓ |
| Make-an-Audio | 1.83e-4 | 0.70e-4 | 3.97e-4 | ✓ |
| Make-an-Audio-2 | 1.94e-4 | 1.45e-4 | 8.22e-4 | ✓ |
| Stable Audio Open | 6.68e-4 | 1.73e-4 | 9.77e-4 | ✓ |
| Tango | 9.85e-4 | 1.86e-4 | 1.054e-3 | ✓ |
| Tango2 | 9.84e-4 | 1.86e-4 | 1.054e-3 | ✓ |

All 7 measured values fall within the predicted range. Tango/Tango2 sit near the upper end, confirming the higher bound is necessary.

## Input taxonomy

| Input | Source | Notes |
|-------|--------|-------|
| `provider` | **user-supplied** | Resolves data-center PUE/WUE and default zone. |
| `model_name` | **user-supplied** | Resolves architecture, FLOPs and defaults from the model repository. |
| `task` | **user-supplied** | One of `txt2audio`, `audio2audio`. |
| `duration_s` | **user-supplied** | Output audio duration in seconds (default 10.0). |
| `n_samples` | **user-supplied** | Number of audio clips; energy scales linearly. |
| `denoising_strength` | **user-supplied** (audio2audio only) | $0$–$1$, sets executed steps for `audio2audio`. |
| `num_inference_steps` | **assumed** | Falls back to per-model default. |
| `guidance_scale` / CFG | **assumed** | Default on $\Rightarrow$ $2\times$ denoise FLOPs. |
| FLOPs / parameter count | **assumed** | From the repository entry; estimated with $2 \times P \times L_{\text{latent}}$. |
| `quantization_bits` $= 16$ | **assumed** | Inherited from the image/LLM methodology. |
| `gpu_memory` $= 80$ GB | **assumed** | Inherited from the image/LLM methodology. |
| `batch_size` $= 1$ | **assumed** | Audio models run single-sample at inference. |
| PUE / WUE / electricity mix | **assumed** | From `PROVIDER_CONFIG_MAP` and the zone. |

## Editing tasks: audio2audio

The `audio2audio` task follows the same strength-gated SDEdit approach as image editing:

$$T_{\text{eff}} = \operatorname{round}(\text{strength} \times T).$$

The executed step count is grounded (real documented pipeline behavior), but the end-to-end energy mapping is **unvalidated** for audio:

- The **input-encode overhead** (VAE-encode of the source audio before noise injection) is not measured.
- The **per-step energy parity** with `txt2audio` is uncertain — conditioning on a reference audio may change the cost of a step.
- There are **no direct energy measurements** of `audio2audio` workflows in the calibration data.

EcoLogits therefore returns a flagged `RangeValue` for all `audio2audio` requests and attaches the `modality-audio-editing-unvalidated` warning:

$$E_{\text{GPU}}^{\text{audio2audio}} = \text{RangeValue}\big(E_{\text{GPU}}(T_{\text{eff}}),\ E_{\text{GPU}}(T)\big).$$

## Architecture-to-FLOPs map

```mermaid
flowchart LR
    txt["Text prompt"] --> enc["Text encoder<br/>CLAP / T5 (1 pass, &lt;5% FLOPs)"]
    enc --> loop["Denoiser (U-Net / DiT)<br/>steps × CFG (&gt;85% FLOPs)"]
    src["Source audio<br/>(audio2audio)"] -->|"VAE-encode + strength gate"| loop
    loop --> dec["VAE / autoencoder decode<br/>(1 pass)"]
    dec --> voc["Vocoder (HiFi-GAN)<br/>mel models only (~10% FLOPs)"]
    voc --> out["Waveform output"]
    dec -->|"Stable Audio Open (direct)"| out
```

## Closed audio models

Three major proprietary audio generation services — **Suno**, **Udio**, and **ElevenLabs** — are **excluded from v1** of this methodology. Their underlying architectures have not been publicly confirmed to be latent diffusion models; evidence suggests they may use autoregressive token-based generation (language-model-style) rather than iterative denoising. Applying a diffusion-based FLOPs proxy to an autoregressive pipeline would use the fundamentally wrong energy model family and produce misleading results. These services will be included in a future version once their architecture basis is confirmed or energy benchmarks become available.

## Assumptions and limitations

**Assumptions:**

- Audio duration maps linearly onto the frame-scaling slots; `duration_attn_fraction` is an architecture estimate, not a fitted value.
- Pipeline overhead $\varphi = 1.20$ for mel models (vocoder included), $1.10$ for direct-decode models.
- CFG doubles per-step FLOPs when on.
- `batch_size = 1`, `quantization_bits = 16`, `gpu_memory = 80 GB`.
- FLOPs estimated as $2 \times P_{\text{total}} \times L_{\text{latent}}$; this is a transformer approximation, especially uncertain for conv-U-Net mel architectures.

**Limitations:**

- **Single duration calibration point:** all 7 models were measured only at 10 s. Duration scaling is extrapolated, not fitted.
- **A40 hardware:** calibration is on NVIDIA A40 (~150 TFLOPS FP16), which is ~2× less efficient than A100 and ~4× less efficient than H100. Real deployments on newer GPUs would sit toward the lower end of the η range.
- **FLOPs formula uncertainty for U-Net mel:** the transformer $2 \times P \times L$ formula overstates conv-U-Net FLOPs (spatial pyramid structure; not all params operate at every spatial location). This is the primary source of the wide η band width (5.7×).
- **No vocoder FLOPs measurement:** HiFi-GAN overhead is estimated (~10% of denoising FLOPs); not directly measured in the calibration dataset.
- **audio2audio unvalidated:** editing energy is bounded but not measured.
- **Closed model exclusion:** Suno, Udio, ElevenLabs are excluded pending architecture confirmation.

## References

| Reference | Used for |
|-----------|----------|
| *Diffused Responsibility: Analyzing the Energy Consumption of Generative Text-to-Audio Diffusion Models* — Passoni et al., WASPAA 2025 ([arXiv:2505.07615](https://arxiv.org/abs/2505.07615)) | Primary source for measured GPU energy (CodeCarbon/NVML, NVIDIA A40); step sweep data; 7-model benchmark |
| *Stable Audio Open* — Evans et al. ([arXiv:2407.14358](https://arxiv.org/abs/2407.14358)) | Stable Audio Open architecture; 44 100 Hz autoencoder with 2048× compression ratio ($L \approx 21.5$ tokens/s) |
| *AudioLDM: Text-to-Audio Generation with Latent Diffusion Models* — Liu et al. ([arXiv:2301.12503](https://arxiv.org/abs/2301.12503)) | AudioLDM architecture and latent parameterisation |
| *AudioLDM 2* — Liu et al. ([arXiv:2308.05734](https://arxiv.org/abs/2308.05734)) | AudioLDM2 architecture |
| *Make-An-Audio* — Huang et al. ([arXiv:2301.12661](https://arxiv.org/abs/2301.12661)) | Make-an-Audio architecture |
| *Make-An-Audio 2* — Huang et al. ([arXiv:2305.18474](https://arxiv.org/abs/2305.18474)) | Make-an-Audio-2 architecture |
| *TANGO* — Ghosal et al. ([arXiv:2304.13731](https://arxiv.org/abs/2304.13731)) | Tango architecture; FLAN-T5 + latent diffusion pipeline |
| *Tango 2* — Majumder et al. ([arXiv:2404.09956](https://arxiv.org/abs/2404.09956)) | Tango2 architecture |
| *Make Some Noise* — [arXiv:2503.22275](https://arxiv.org/abs/2503.22275) | Audio tokenization context; latent sequence length estimates |
| *SDEdit* — Meng et al. ([arXiv:2108.01073](https://arxiv.org/abs/2108.01073)) | Strength-gated noise schedule for audio2audio editing |
| [Image Generation](image_generation.md) | Shared FLOPs energy core, η derivation, pipeline overhead methodology |

## :material-scale-balance: License

**This work is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)**
<img style="height:22px!important;margin-left:3px;vertical-align:text-bottom;" src="https://mirrors.creativecommons.org/presskit/icons/cc.svg?ref=chooser-v1" alt="">
<img style="height:22px!important;margin-left:3px;vertical-align:text-bottom;" src="https://mirrors.creativecommons.org/presskit/icons/by.svg?ref=chooser-v1" alt="">
<img style="height:22px!important;margin-left:3px;vertical-align:text-bottom;" src="https://mirrors.creativecommons.org/presskit/icons/sa.svg?ref=chooser-v1" alt="">
