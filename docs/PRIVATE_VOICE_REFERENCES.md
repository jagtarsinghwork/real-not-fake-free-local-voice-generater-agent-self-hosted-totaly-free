# Private repository voice references

Six approved reference WAV files are intentionally versioned for testing on the owner's machines: Komal, Meera, Tara, Kavya, Naina and Riya. Total size is approximately 2.8 MiB. These recordings are private data, not covered by the project MIT license or granted for public redistribution. All other recordings, generated audio, databases and model weights remain ignored.

After cloning or pulling this private repository on Ubuntu, install the prerequisites listed in README.md, then run `python3.11 setup.py` (or `python3.11 setup.py --cuda` with a supported NVIDIA setup). The full profile is required for Chatterbox. Model weights and environments are downloaded/created separately; no reference copying is necessary. CPU cloning is supported but slower.

On a headless server, start `.venv/bin/python -m uvicorn app.api:app --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers`. From your client machine use `ssh -L 8000:127.0.0.1:8000 USER@SERVER`, then open http://127.0.0.1:8000 locally.

Paths and SHA-256 checksums are recorded in private-voice-references.json. Keep these paths unchanged: voice IDs depend on them. No previous generated audio or database is needed to synthesize new speech.

Before making this repository public, remove these recordings from every published branch/tag and its Git history, or create a separate clean source-only repository. Deleting the files in the latest commit or changing .gitignore alone does not remove historical copies. Existing private clones will retain their copies.
