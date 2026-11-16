# HAV-VOICE-GENERATER-TESTER-FOR-R&D

Self-hosted Hindi text-to-speech, consent-based voice cloning and product voice answers, with a React + TypeScript interface and a Python API. Runs locally on macOS Apple Silicon; includes deployment configuration for Ubuntu NVIDIA hosts and a Vercel frontend.

Independent community integration—not an official product of Indus Labs, Kyutai, hexgrad or Resemble AI.

## Features

- Hindi/Hinglish speech with Indus; additional Kokoro voices and Chatterbox custom references in the full setup.
- Tone, speed, pitch, delivery, variable sentence pauses and subtle room effects; listen and download.
- Progress stages, estimated percentage, elapsed time, input-token and audio-chunk counts. These are not generated language-model token counts.
- Up to 700 characters for custom speech and 1,000 for other voices; longer custom speech is split into short segments.
- Product-specific approved Hindi answers, multilingual E5 semantic retrieval, context-scoped API keys and reusable audio cache.
- PDF/Markdown/text preview and pasted source text; review excerpts into approved answers. JSON supports bulk FAQ import.
- Local SQLite audio history, descriptive filenames and saved voice settings.

This is retrieval of approved answers, not a general-purpose LLM. Unknown questions receive a clarification response. Audio effects cannot guarantee human-level expressiveness.

## Quick start

Prerequisites: Python **3.11** with venv, Git, curl, FFmpeg and Node **22.12+** with npm. Ubuntu also needs libsndfile and a working NVIDIA driver for CUDA. Install prerequisites using your operating system's package manager first; the bootstrap does not install system packages or use sudo.

After cloning this repository, run inside its folder:

```sh
python3.11 setup.py --plan
python3.11 setup.py
.venv/bin/python launch.py
```

Open http://127.0.0.1:8000. Keep the terminal running.

**Git clone alone does not download models.** Running `setup.py` creates project-local environments, installs dependencies, downloads pinned model files, verifies SHA-256 hashes and builds the frontend. The full setup downloads several GB; allow additional disk space for Python/Torch environments. It does not download anyone's personal recordings.

For a smaller Indus + semantic search installation:

```sh
python3.11 setup.py --profile core
```

For Ubuntu CUDA custom speech:

```sh
python3.11 setup.py --cuda
```

[Detailed setup and troubleshooting](docs/SETUP.md) · [Deployment](deploy/README.md)

## Knowledge base

Choose a product context in **Knowledge base**. Upload a text-based PDF (5 MB / 50 pages maximum), Markdown or UTF-8 text file, or paste text. Select a Hindi answer excerpt, choose **Use selected text as draft answer**, add a question and alternate questions, then save. Scanned PDFs need external OCR. Extraction does not automatically translate or invent answers.

Bulk JSON format (up to 100 entries):

```json
[{"question":"कीमत क्या है?","aliases":["price kitna hai","What is the price?"],"answer_hi":"यहाँ अपने उत्पाद की सही कीमत लिखें।"}]
```

Use **Ask your product** to test. Product keys restrict retrieval to their assigned context; manage them in **Connection & keys**. Keep keys on your calling application's server, not in public frontend code.

Example request, using an actual issued key in the shell variable:

```sh
curl http://127.0.0.1:8000/qa/ask \
  -H "Authorization: Bearer $PRODUCT_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"question":"price kitna hai"}'
```

Poll the returned job URL and fetch its audio URL with the same authorization. Local API documentation: `/docs`. [Bombay project knowledge export prompt](docs/KNOWLEDGE_EXPORT_PROMPT.md).

## Performance and privacy

A local M2 test generated 46.56 seconds of custom audio from 700 characters in 267.25 seconds. This is one measured run, not a throughput guarantee. Cached audio avoids synthesis; uncached cloning is not currently real-time. GTX 1650 Ti 4 GB performance remains unverified; CPU fallback may be necessary.

Models and recordings stay on the backend machine during inference. Setup downloads from upstream services. Hosting, tunnels and browser clients introduce their own network/data flows; see the [draft privacy policy](legal/privacy.md). Private recordings, outputs, database, environments and weights are excluded from Git. Retention cleanup, billing and subscription management are not implemented.

## Licenses, credits and commercial use

First-party application code: [MIT](LICENSE). This **does not relicense** model weights, dependencies, datasets or voices. See [NOTICE](NOTICE), [third-party licenses](THIRD_PARTY_NOTICES.md) and [public attribution](legal/attribution.md).

- Indus Pocket TTS: Indus Labs, derived from Kyutai Pocket TTS; CC BY 4.0 weights with additional release use conditions.
- Kokoro: hexgrad, Apache-2.0 weights; Kokoro ONNX integration by thewh1teagle.
- Chatterbox / Perth: Resemble AI, MIT releases; speaker rights remain separate.
- Multilingual E5-small: E5 authors / Microsoft Research; ONNX conversion by Xenova, MIT model.
- Optional existing Priyamvada/Piper research installations have separate restrictions. Priyamvada is excluded from bootstrap and blocked when `TTS_COMMERCIAL=1`.

A paid service may be possible after model/build-specific license and voice-rights review. This repository is not a legal-clearance certificate or a production subscription platform. Read the [commercial-use checklist](docs/COMMERCIAL_USE.md). Personal testing consent is not automatically permission for paid voice use.

[Terms (draft)](legal/terms.md) · [Privacy (draft)](legal/privacy.md) · [Acceptable use (draft)](legal/acceptable-use.md). Replace operator/contact/jurisdiction placeholders and review before public launch. Built website pages expose these drafts and model attribution.

## Development and publishing

```sh
.venv/bin/python -m unittest test_delivery test_voice_controls test_product_api test_document_import
python3 scripts/build_public_pages.py
npm run build --prefix frontend
```

Regenerate public pages **before** building when changing policy sources. Tests involving semantic retrieval require downloaded core models. Full fresh Ubuntu installation and browser visual verification still need host-specific testing.

[Publishing checklist](docs/GITHUB_PUBLISHING.md) · [Security](SECURITY.md). Do not upload personal voice references or credentials. No public repository or deployment is created by setup.

### Inline speech controls

Voice Studio accepts explicit audio-processing tags in the text. These are DSP
controls, not native emotion prompts. They work through the shared rendering
pipeline, including Komal. Changes apply to following speech until `[reset]`,
which restores the request's delivery settings. Untagged text keeps its usual path.

- `[slowly]` / `[quickly]`: speed 0.85 / 1.15.
- `[speed:0.9]`: absolute speed from 0.8 to 1.2.
- `[softly]` / `[normal volume]`: attenuation −6 dB / 0 dB. This is not whispering.
- `[volume:-6]`: attenuation from −18 to 0 dB; no amplification.
- `[pitch:-1]`: pitch shift from −2 to 2 semitones, not a character voice.
- `[echoing]` / `[dry]`: existing subtle room reflections / dry audio.
- `[pause]` / `[pause:500ms]`: 300 ms / specified silence from 0 to 2000 ms.
- `[reset]`: restore the selected request settings.

Example: `[softly] नमस्ते। [pause:500ms] [reset] मैं आपकी मदद कर सकती हूँ।`

Explicit pauses are inserted after speech processing, so speed changes do not
shorten them. Up to 32 segments and 10 seconds of explicit silence are allowed.
Tagged rendering requires FFmpeg, may take longer and may change continuity at
segment boundaries. Unsupported tags (including cough, laughter, whispering,
singing, emotions, character voices and background sound effects) are rejected;
they are never silently advertised as supported. Every generated clip retains
the original tagged text/settings in the audio library. Old cached renders are
invalidated by the speech-control cache version.
