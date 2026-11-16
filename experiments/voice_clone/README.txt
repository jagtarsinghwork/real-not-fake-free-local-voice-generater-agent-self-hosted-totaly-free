Local Hindi cloning experiment

Separate environment: .venv-clone (does not change .venv or production API).
Model: ResembleAI/chatterbox, pinned revision in download_model.py, multilingual V3.
Model directory: models/chatterbox.

1. Download with a Python environment containing huggingface_hub:
   .venv/bin/python experiments/voice_clone/download_model.py
2. Run the offline reference-voice test:
   .venv-clone/bin/python experiments/voice_clone/test_hindi.py
3. Inspect outputs/recording_audit/komal_test.json and listen to komal_hindi_preview.wav.

The test uses candidate_01.wav as reference. The user reports that Komal is their sister, supplied these AI-processed recordings, and gave permission to use her voice for this learning/testing project. No model fine-tuning is performed. Source AI processing service remains unknown. Audio validity does not establish naturalness or speaker similarity; listen to the result before selecting it.

Verified on this Mac: reference-conditioned Hindi generation succeeded using MPS.
First measured run: 20.29 s model load, 40.51 s generation, 2.76 s output at 24 kHz.
Process peak RSS was 2.78 GiB; this is not total unified/GPU memory usage.
The output passed finite/nonzero audio checks. Speaker similarity, pronunciation and naturalness have not been assessed by listening.
This experimental backend is not yet connected to the existing web app.
Hindi-only test skips Chinese tokenizer setup to prevent unrelated automatic downloads.
