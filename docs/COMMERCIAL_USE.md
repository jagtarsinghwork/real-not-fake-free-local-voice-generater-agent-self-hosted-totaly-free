# Selling a hosted subscription: conditional, not automatically cleared

Charging for an open-source application or a hosted service is possible in principle. A subscription may sell hosting, compute, storage, support and integration. MIT, Apache-2.0 and CC BY 4.0 can permit commercial use under their respective conditions. They do not prove that every voice, dataset, dependency, brand use or customer workflow is cleared. An MIT code license does not grant exclusive rights to this project; other people may also reuse and sell MIT-covered code under that license.

## Component boundaries

- **Indus / Kyutai:** preserve CC BY attribution, license links and modification information for the model, plus the incorporated prohibited-use terms. Model source: https://huggingface.co/Indus-Labs/indus-pocket-tts . CC BY conditions: https://creativecommons.org/licenses/by/4.0/ .
- **Kokoro:** Apache-2.0 weights support commercial use; preserve the release notices and evaluate voice/data rights and bundled phonemizer obligations. Source: https://huggingface.co/hexgrad/Kokoro-82M .
- **Chatterbox / E5:** MIT notices permit commercial use of covered artifacts; voice consent, submitted documents and service obligations remain separate. Sources: https://huggingface.co/ResembleAI/chatterbox and https://huggingface.co/intfloat/multilingual-e5-small .
- **Priyamvada:** exclude from paid use unless separately cleared. Its card identifies noncommercial dataset terms and incomplete rights provenance. Bootstrap does not install it; `TTS_COMMERCIAL=1` rejects its requests. This switch is only a restriction, not certification that every other use is legal.
- **Piper / eSpeak / FFmpeg:** GPL is not a ban on charging. But shipping combined software or binaries can create source, license and redistribution obligations. A hosted service and distribution of an installer/container are different cases. Review the exact packages/builds with counsel before distribution; do not assume the whole dependency stack becomes MIT.
- **Custom voices:** documented personal/testing permission is not automatically permission to sell subscriptions using that voice. Establish the speaker's agreed commercial scope, permitted users/content, duration, withdrawal process and any compensation. Check the terms of any service previously used to transform a recording. This project cannot verify those rights automatically.

## Before taking payments

1. Identify the operator, jurisdiction, customer locations and business activity. Have the draft Terms, Privacy, Acceptable Use and subscription disclosures reviewed for that operation.
2. Confirm voice/content rights and preserve the required attribution and notices. Do not use upstream brands as if this were their official product.
3. Complete customer authentication, tenant isolation review, rate limits/quotas, billing/renewal/cancellation/refund handling, abuse response and data deletion/export processes. Existing owner + product keys are not a finished subscription platform.
4. Benchmark concurrency, latency and memory on the production machine. A 4 GB GPU and a Cloudflare tunnel do not guarantee real-time audio or production availability.
5. Review dependency/source obligations for the exact artifact distributed; generate an inventory, keep model revision manifests and never publish personal recordings, customer databases, keys or private outputs.

No checkout or payment collection is implemented. Policy drafts contain placeholders on purpose. Attribution and a privacy page alone cannot guarantee that no policy/legal issue will arise.
