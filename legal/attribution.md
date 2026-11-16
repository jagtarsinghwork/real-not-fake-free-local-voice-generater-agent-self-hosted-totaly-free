# Models and open-source attribution

HAV-VOICE-GENERATER-TESTER-FOR-R&D is an independent integration project, not an official product of or endorsed by the upstream organizations below. We integrate existing models; we do not claim to have trained them.

## Hindi speech

Uses **Indus Pocket TTS by Indus Labs**, derived from **Kyutai Pocket TTS by Kyutai**, under CC BY 4.0 and the release's incorporated prohibited-use conditions. Indus's modifications include Hindi/Hinglish fine-tuning, a new tokenizer, distillation from 24 to 6 layers and removal of the audio encoder. This application adds UI, retrieval, caching and audio effects; it uses pinned model weights without fine-tuning them.

[Indus model](https://huggingface.co/Indus-Labs/indus-pocket-tts) · [Kyutai model and use conditions](https://huggingface.co/kyutai/pocket-tts) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Additional speech and reference conditioning

**Kokoro-82M by hexgrad**: Apache-2.0 model release. **kokoro-onnx by thewh1teagle**: MIT runtime and conversion tooling; underlying model terms remain. **Chatterbox Multilingual and Perth by Resemble AI**: MIT-covered releases, with model watermarking preserved. Model licenses do not provide permission to clone a person.

[Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) · [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) · [Chatterbox](https://github.com/resemble-ai/chatterbox) · [Perth](https://github.com/resemble-ai/Perth)

## Semantic retrieval

**Multilingual E5-small by the E5 authors / Microsoft Research**, using **Xenova's quantized ONNX conversion**. E5 is an embedding/retrieval model, not the author of the operator's approved answers.

[E5 model](https://huggingface.co/intfloat/multilingual-e5-small) · [ONNX conversion](https://huggingface.co/Xenova/multilingual-e5-small)

## Runtime components and restricted optional voices

The project uses React, TypeScript, Vite, FastAPI, PyTorch, ONNX Runtime, tokenizers, pypdf, FFmpeg and other packages under their own licenses. Kokoro's phonemizer includes eSpeak NG. GPL/LGPL obligations are separate from this application's original-code MIT license and depend on actual distribution/builds.

Piper is GPL-3.0-or-later. Priyamvada's card identifies a CC BY-NC-SA dataset and does not establish commercial clearance. It is omitted from the bootstrap and blocked in commercial mode. Personal reference recordings and generated user audio are not included in the public repository's license.

[Piper licensing](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md) · [FFmpeg licensing](https://ffmpeg.org/legal.html) · [eSpeak NG](https://github.com/espeak-ng/espeak-ng)

Preserve the source repository's NOTICE, THIRD_PARTY_NOTICES.md, model manifests and upstream license files when redistributing. No upstream endorsement or complete legal clearance is implied.
