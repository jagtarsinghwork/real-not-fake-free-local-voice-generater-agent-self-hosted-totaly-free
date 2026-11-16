# Setup and model downloads

Use Python 3.11 on Apple Silicon macOS or Ubuntu. Install Git, curl, FFmpeg, Python venv support and Node 22.12+ first. CUDA requires an independently installed compatible NVIDIA driver. No elevated commands are run by bootstrap.

Run `python3.11 setup.py --plan` to inspect without changes. `python3.11 setup.py` installs full support; `--profile core` installs Indus and semantic retrieval only. `--cuda` selects CUDA 12.4 Torch wheels in the separate clone environment on Linux. `--skip-frontend` skips Node checks/build; `--download-only` downloads weights only; `--verify-only` checks existing model hashes without network or changes.

Models are stored in `indus-pocket-tts`, `models/semantic`, `models/kokoro` and `models/chatterbox`. Main Python dependencies go in `.venv`; incompatible clone dependencies go in `.venv-clone`. `requirements-base.txt` is the bootstrap dependency set; `requirements.txt` is an existing development environment snapshot, not the portable bootstrap recipe.

Full setup needs several GB for weights plus environments and download space. Download hashes and revisions are committed in manifests. A mismatched existing file is never silently overwritten: move that individual file aside and rerun after investigating. Interrupted `.partial` files can be downloaded again. Internet access and upstream availability are required for installation. Git clone itself downloads no weights.

Launch with `.venv/bin/python launch.py`. For a terminal-only server use `.venv/bin/python -m uvicorn app.api:app --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers`. Only one worker is supported by the in-process job/model lifecycle.

Custom voices require your own authorized reference recording. Put recordings in `recordings/`; select a reference in the studio. No personal reference is included in public clones. Do not use other people's recordings without the relevant permission. Review generated audio; a similar voice is not guaranteed from every sample.

If dependencies fail, retain the error and check Python/Node versions. Do not mix clone and main environments. If CUDA runs out of memory, configure `TTS_CLONE_DEVICE=cpu` (slower); inspect the deployment environment example for supported settings. Four GB VRAM does not guarantee every custom generation fits.

For Vercel build `frontend` with `npm ci && npm run build`; output is `dist`. Configure backend HTTPS URL in Connection & keys or `VITE_API_BASE_URL`. Never place admin secrets in a `VITE_` variable. Configure exact backend CORS origins and admin authentication before a tunnel; follow `deploy/README.md`. Subscription billing is not included.
