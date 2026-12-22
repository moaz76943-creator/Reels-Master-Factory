# Arabic Voice Rights & Open-Source Audit (2026-12)

> **Fail-Closed Policy:** `rights_gate_publish` stays **`BLOCKED`** unless ALL 6 layers are verified clean for commercial ad-monetized output (`code`, `weights_or_service`, `training_data`, `reference_voice`, `voice_identity`, `output`) **and** Saleem signs off by listening.

| Option | License (Code / Weights) | Training Data & Voice Provenance | CPU-Only Practical? | Commercial Ad Monetization | Status |
|---|---|---|---|---|---|
| **`human_wav` (Consented Male Speaker)** | N/A (direct recording) | **6/6 VERIFIED** with written consent ID | Instant (FFmpeg DSP only) | **ALLOWED** | **Gold-Standard Path** |
| **`SILMA TTS v1`** (`silma-ai/silma-tts`, 150M F5-TTS diffusion) | **Apache-2.0** (code & weights) | Pretrained on curated public + proprietary corpus (card states commercial-friendly); **MUST supply your own `<8s` consented male reference WAV**! | Slow without GPU (RTF `0.12` quoted on RTX 4090) | **CONDITIONAL YES** (after owned ref WAV + listening QA) | **Top Open AI Candidate** |
| **`Habibi-TTS` (regional splits!)** | **SADA Cascade Warning!** `Unified`, `SAU`, and `UAE` checkpoints inherit **`CC-BY-NC-SA`** from SADA/Mixat; only `ALG`, `EGY`, `IRQ`, `MAR`, **`MSA`** checkpoints ship under **Apache-2.0** (`h9-tec/Arabic-Speech-Handbook`). | Mixed open ASR corpora — verify specific checkpoint card before commercial use! | Slow on CPU | `Unified/SAU/UAE`: **BLOCKED**; `MSA`: Needs per-layer audit | Watchlist (MSA only) |
| **`MahmoudIbrahim/A3S`** (0.6B, Qwen3-TTS-12Hz-0.6B-Base) | **Apache-2.0** (`README.md`) | Supports MSA/Saudi/Emirati with built-in speakers `omar`, `fahad`, `hanouf`. **`training_data` / `reference_voice` / `voice_identity` provenance NOT documented on model card -> `UNKNOWN`**! | Heavy (0.6B; benchmarked on A10 GPU, RTF 0.18) | **BLOCKED pending provenance** | Watchlist (monitor card updates) |
| **`Nabra Arabic TTS`** (Kokoro-82M MSA fine-tune) | Requires checking HF card for exact training data license | Listed in `Arabic-Speech-Handbook` as lightweight MSA option | Likely fast on CPU (82M) | **UNKNOWN — NOT AUDITED** | Watchlist |
| **`Fasih` (RHVoice non-neural)** (`riadassoum/Fasih`) | Non-neural rule/HTS (`Amjad` Saudi male MSA 25K CC BY 4.0) | Clean data listing, **robotic/non-neural quality** likely below cinema target | Very fast on CPU | Check GPL/RHVoice & CC BY 4.0 attribution | Fallback / Accessibility only |
| **`edge_tts_prototype`** (`ar-SA-HamedNeural`) | LGPL-3.0 client ONLY | Hosted Microsoft Edge Read Aloud; Microsoft terms restrict commercial TTS to Paid Azure S0 | Fast (requires internet) | **BLOCKED** | **Prototype Only** |
| **`audarai/Audar-TTS-V1-Flash`** *(from Hub)* | `AudarAI Open License v1.0` (unverified text) | Zero-shot 553M GGUF; consent/policy rules apply; MSA quality & training data unaudited | Possibly CPU via GGUF (untested) | **UNKNOWN — NOT AUDITED** | `UNDER_REVIEW` (Hub) |
| **`oaattia/VoiceTut-TTS`** *(from Hub)* | Apache-2.0 (model card) | OmniVoice fine-tune, 17 voices, **Egyptian dialect focus**; training-data/voice provenance unaudited | Unknown on CPU | **UNKNOWN — NOT AUDITED** | `UNDER_REVIEW` (Hub) |
| **XTTS-v2 / Fasih-TTS-V1 / EGTTS** | Coqui CPML (**non-commercial**) | Inherited CPML | Slow | **BLOCKED** | Hard-banned |

## Key 2026 Pronunciation Insight (MDPI *Information* 2026, 17(12), 1263)
- *To Vowelize or Not? Inference-Time Diacritization for Zero-Shot Arabic TTS* tested 749 MSA/Saudi utterances across 6 zero-shot TTS models:
  - **Spelled-out numbers dramatically beat bare digits** (exact recovery jumped from `<=16%` with digits to **`84%`** when spelled out!) — validates our `script_validator.py` zero-digit rule!
  - **Diacritization impact is model-dependent:** full automatic Tashkeel **hurt** Habibi models heavily (CER `13.7% -> 57.9%`), mildly hurt others, and helped XTTS-v2 (`10.0% -> 7.8%`). **Actionable factory rule:** keep `text_tts_vocalized` for human/SILMA/Edge TTS, and store clean `text_subtitle` separately so any model can pick its optimal conditioning mode without touching display text!
