# Third-party models, attribution and license boundaries

Reviewed 2026-11-14. This is an integration inventory, not a legal-clearance certificate or a complete transitive license audit. Preserve upstream notices and the exact licenses shipped with each artifact. Requirements differ between running a hosted service, distributing source, and shipping compiled applications/containers/weights.

| Component | Attribution / source | License or terms | Release implications |
|---|---|---|---|
| Indus Pocket TTS | [Indus Labs](https://huggingface.co/Indus-Labs/indus-pocket-tts), derived from [Kyutai Pocket TTS](https://huggingface.co/kyutai/pocket-tts) | Weight assets CC BY 4.0; scripts MIT; Indus release additionally incorporates Kyutai prohibited uses | Credit both, link license, identify modifications; no endorsement. Preserve consent/anti-fraud conditions. |
| Pocket TTS runtime | [Kyutai](https://github.com/kyutai-labs/pocket-tts) | MIT runtime, separate from weights | Preserve copyright/license notice. |
| Kokoro-82M / voices | [hexgrad](https://huggingface.co/hexgrad/Kokoro-82M) | Apache-2.0 model release | Preserve license/NOTICE where supplied, modification notices and applicable voice/data credits. Do not imply official affiliation. |
| Kokoro ONNX runtime/conversion | [thewh1teagle](https://github.com/thewh1teagle/kokoro-onnx) | MIT runtime; upstream model terms remain | Converted model is not an original model created by this project. |
| Chatterbox Multilingual / Perth | [Resemble AI Chatterbox](https://github.com/resemble-ai/chatterbox), [weights](https://huggingface.co/ResembleAI/chatterbox), [Perth](https://github.com/resemble-ai/Perth) | MIT notices for these releases | Preserve notices and built-in watermarking. Model license does not supply a person's voice rights. |
| Multilingual E5-small | [E5 authors / Microsoft Research](https://huggingface.co/intfloat/multilingual-e5-small) | MIT model card | Retain model attribution/license metadata. |
| E5 ONNX conversion | [Xenova](https://huggingface.co/Xenova/multilingual-e5-small) | Underlying E5 license applies | Quantized conversion is downloaded, not trained here. |
| Piper runtime (optional, existing research installs) | [Open Home Foundation](https://github.com/OHF-Voice/piper1-gpl) | GPL-3.0-or-later | GPL does not prohibit charging money. Distribution/combined-work/source obligations need review; not covered by this project's MIT grant. |
| Priyamvada voice (not in bootstrap) | [Model card](https://huggingface.co/rhasspy/piper-voices/blob/main/hi/hi_IN/priyamvada/medium/MODEL_CARD); trained by PravalX; dataset AI4Bharat/indicnlp_corpus | Card lists dataset CC BY-NC-SA 4.0, not a comprehensive model-rights grant | Not cleared for paid use; exclude unless separately cleared. The Piper project explicitly does not grant voice rights. |
| eSpeak NG (phonemizer dependency) | [eSpeak NG](https://github.com/espeak-ng/espeak-ng) | GPL-3.0-or-later / component notices | The Python loader's license does not replace the bundled engine's license. Review source obligations before distributing binaries. |
| FFmpeg | [FFmpeg license guide](https://ffmpeg.org/legal.html) | LGPL-2.1-or-later baseline; optional GPL/nonfree components affect actual binary terms | Installed externally and invoked as a subprocess. Inspect your build; do not claim every FFmpeg binary is LGPL-only. |
| React, TypeScript, Vite, FastAPI, PyTorch, ONNX Runtime, tokenizers, pypdf and other dependencies | Upstream package metadata and notices | Multiple permissive/copy-left licenses depending on package/build | Keep package notices; `scripts/license_inventory.py` emits installed metadata but is not an SBOM/compliance guarantee. |

## Required model credit

> Uses Indus Pocket TTS by Indus Labs, derived from Kyutai Pocket TTS by Kyutai, under CC BY 4.0 and the release's additional prohibited-use conditions. Indus modified the base with Hindi/Hinglish fine-tuning, tokenizer changes, layer distillation and encoder removal. This application adds integration, retrieval, caching and audio effects; it does not claim to have trained the underlying model.

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) permits commercial reuse subject to its conditions; it does not waive privacy, personality or other third-party rights. [Piper licensing guidance](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md) explains why a dataset-license line is not complete voice-model clearance.

## Pinning and redistribution

Model revision/SHA-256 manifests are in the repository. The installer retrieves weights from upstream and verifies expected hashes. Core notices are preserved in `third_party/licenses/`; installed packages carry additional notices. We do not bundle personal references, user data or model weights in Git. If you later distribute containers, wheels, binaries or mirrored weights, perform a package/build-specific review and provide corresponding source/offers where required. A source URL alone is not automatically sufficient for every GPL distribution obligation.
