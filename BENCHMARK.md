# Measured Apple M2 benchmark

Measured 2026-11-12 (Asia/Kolkata), macOS 26.4, ARM64, Apple M2, 16 GiB RAM. Python 3.11.18, PyTorch 2.15.0, pinned Pocket TTS commit 0c2db3b. One CPU thread, Inaya voice, offline local assets. Standard and INT8 ran sequentially in separate processes. No MPS benchmark: the official load API documents CPU, and this model has no documented MPS configuration.

Generation timing includes normalization, synthesis, WAV writing, and validity inspection. Initialization is engine construction including imports/model loading; it excludes interpreter startup. RSS is sampled after requests, not peak allocation; macOS memory compression and other system activity affect it. These are single-run observations, not controlled lab comparisons.

| Mode | Initialization (s) | First request (s) | First audio duration (s) | Warm short mean (s) | Warm long mean (s) | Short mean RTF | Long mean RTF | Observed RSS (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| standard | 6.291 | 0.538 | 2.20 | 0.465 | 1.905 | 0.212 | 0.206 | 574–796 |
| int8 | 5.856 | 0.774 | 2.36 | 0.632 | 3.170 | 0.287 | 0.339 | 421–896 |

RTF = generation seconds / audio seconds; below 1 means faster than real time. Standard precision was faster in this run and remains the default. INT8 works using the runtime’s torch.ao/QNNPACK ARM fallback, but emitted PyTorch deprecation and reduce_range warnings. TorchAO was not installed. MPS was not tested.

## Individual warm samples

| Mode | Sample | Generation (s) | Audio (s) | RTF | RSS (MiB) |
|---|---|---:|---:|---:|---:|
| standard | short_warm_1 | 0.465 | 2.20 | 0.211 | 796.1 |
| standard | long_warm_1 | 1.872 | 9.32 | 0.201 | 783.0 |
| standard | short_warm_2 | 0.454 | 2.20 | 0.206 | 705.0 |
| standard | long_warm_2 | 1.861 | 9.16 | 0.203 | 699.4 |
| standard | short_warm_3 | 0.478 | 2.20 | 0.217 | 659.4 |
| standard | long_warm_3 | 1.982 | 9.32 | 0.213 | 604.9 |
| int8 | short_warm_1 | 0.551 | 2.20 | 0.250 | 892.0 |
| int8 | long_warm_1 | 2.623 | 9.40 | 0.279 | 896.0 |
| int8 | short_warm_2 | 0.559 | 2.20 | 0.254 | 856.7 |
| int8 | long_warm_2 | 3.558 | 9.48 | 0.375 | 420.7 |
| int8 | short_warm_3 | 0.785 | 2.20 | 0.357 | 426.5 |
| int8 | long_warm_3 | 3.328 | 9.16 | 0.363 | 426.6 |

Short text: नमस्ते जी, आप कैसे हैं?

Long text: जी नमस्ते, आपका मैसेज मिल गया है। मैंने आपकी डिटेल्स चेक कर ली हैं। अभी आपका काम प्रोसेस में है। जैसे ही कोई अपडेट आएगा, मैं आपको बता दूँगी।

## Requested outputs

| WAV | Duration (s) | Generation (s) | Format |
|---|---:|---:|---|
| outputs/hindi_female.wav | 5.56 | 1.996 | 24 kHz mono PCM16 |
| outputs/customer_support.wav | 9.48 | 4.095 | 24 kHz mono PCM16 |
| outputs/hinglish_female.wav | 9.56 | 3.720 | 24 kHz mono PCM16 |

Each requested WAV also has an OGG/Opus counterpart. macOS `afinfo` successfully parsed all three WAVs. Numeric checks verified nonempty, finite, nonzero samples. No subjective listening or transcription accuracy claim is made.

Raw measurements: `outputs/benchmark_standard.json`, `outputs/benchmark_int8.json`. Reproduction: `python benchmark_local.py` and `python benchmark_local.py --int8`; archive existing outputs first because files are never overwritten.

## Integration verification

The local HTTP API passed `/health`, WAV generation, OGG/Opus generation, empty/blank/oversized text and unsupported-format validation (422), overlapping-inference rejection (429), and health responsiveness during inference. Two generation requests reused the same worker PID. A SIGINT shutdown completed successfully. The dynamic-text CLI generated `outputs/cli_test.wav`. Evidence: `outputs/api_verification.json` and `outputs/cli_test.log`.

## Voice and tone extension (12 November 2026)

Kokoro ONNX 0.6.1, ONNX Runtime 1.31.1, one CPU thread. Main model and voice bank match the official release SHA-256 checksums. These are functional smoke measurements, not three-warm-run comparative benchmarks. First Alpha request includes lazy Kokoro initialization.

| Voice | Tone | Generation (s) | Audio (s) | RTF |
|---|---|---:|---:|---:|
| hf_alpha | natural | 11.267 | 6.805 | 1.656 |
| hf_alpha | sweet | 8.762 | 7.076 | 1.238 |
| hf_beta | natural | 7.902 | 6.055 | 1.305 |
| hf_beta | sweet | 7.809 | 6.303 | 1.239 |

All six Inaya tones plus speed/pitch boundary cases and extra pauses generated valid audio (8 cases). Both Kokoro voices passed Natural and Sweet generation (4 cases). All samples were finite, nonempty and 24 kHz. Distinct Alpha/Beta speaker embeddings were verified. These checks do not assess pronunciation or subjective sweetness. Output metadata: `outputs/voice_tests_indus.json` and `outputs/voice_tests_kokoro.json`.
