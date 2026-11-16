# Ubuntu GPU backend + Vercel React frontend

Prepared on the Mac; not installed, benchmarked or published on Ubuntu/Vercel yet.

## Hardware expectations

GTX 1650 Ti has 4 GB VRAM; 24 GB system RAM does not become extra GPU VRAM. Chatterbox may run out of memory, and this configuration is not proven real-time. The backend selects CUDA when available, otherwise MPS/CPU. `TTS_CLONE_DEVICE=cpu` forces fallback. Do not claim a throughput target until testing the exact host. Inaya remains the low-latency default. E5 semantic retrieval and the API run on CPU. Exact audio cache hits avoid speech-model inference.

## Transfer and setup

Copy this project to the Linux user's home directory, excluding `.venv`, `.venv-clone`, `frontend/node_modules`, `.DS_Store` and logs. Mac virtualenvs cannot be used on Linux. Include `indus-pocket-tts/`, `models/`, `recordings/`, `outputs/recording_audit/reference_candidates/`, `data/` and `frontend/dist/`. Keep model licenses and model manifests. Include other outputs if preserving the audio library; cached absolute paths must be relocated by the script below.

Install Python 3.11 with venv support, git, FFmpeg, libsndfile1 and a working NVIDIA driver using the Ubuntu administrator's normal process. Confirm `nvidia-smi`. Run `bash deploy/setup_ubuntu.sh`. CUDA wheels are pinned to the upstream Chatterbox Torch 2.6 dependency; CPU Torch is used in the separate main environment. This installer is prepared but has not been run on Ubuntu.

Run `.venv/bin/python scripts/relocate_library.py` after transferring `data/` and `outputs/`. This only remaps records to existing files inside the new project's outputs folder. It does not delete audio. Use the same Python major/minor release for initial migration.

Copy `deploy/backend.env.example` to `deploy/backend.env`, replace the admin secret and CORS origin, then run:

```sh
set -a
source deploy/backend.env
set +a
.venv/bin/python -m uvicorn app.api:app --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers
```

Use one Uvicorn worker. Synthesis is serialized; new uncached work returns HTTP 429 when busy. Cached job submission can succeed while another take is generating. Jobs return immediately and are polled, avoiding a single long HTTP request across Cloudflare. Generation is not true audio streaming.

For boot startup, customize the supplied systemd unit before installing it with administrator rights. For a named Cloudflare tunnel, replace placeholders in `cloudflared.yml.example` and follow the official instructions: https://developers.cloudflare.com/tunnel/features/locally-managed-tunnels/create-local-tunnel/ . Point it at `http://127.0.0.1:8000`; do not open the backend directly to the Internet. `TTS_PUBLIC=1` requires a secret of at least 32 characters. Keep tunnel credentials and `backend.env` private. Configure tunnel-side request/rate limits before giving access to untrusted clients; this is a single-owner prototype, not a public multi-tenant SaaS platform.

## Vercel

Import `frontend/` as the project root, choose Vite, build `npm run build`, output `dist`. Set `VITE_API_BASE_URL=https://your-tunnel-hostname`. Do not set API keys in VITE variables. The studio Connection tab accepts the admin key for the browser session. Set the exact Vercel origin in backend `TTS_ALLOWED_ORIGINS`. This project has no public registration; product keys provide scoped Q&A access. Deploy guide: https://vite.dev/guide/static-deploy#vercel .

## Context keys and approved answers

Knowledge Base supports separate product IDs and up to 100 JSON FAQ entries per import. Questions and aliases may be Hindi/English/Hinglish; `answer_hi` must be approved Hindi text (max 700 characters). A small embedding model retrieves answers; it does not write new replies or automatically convert arbitrary PDFs/notes into reliable FAQ answers. Low-confidence or ambiguous results return a fixed Hindi clarification with reusable audio. Thresholds are similarity heuristics, not probabilities; calibrate with real product questions before production.

Create a product-scoped key in Connection & keys. A scoped key can only call Q&A, health and its own Q&A job/audio endpoints, not read/edit other contexts or the admin library. Give server-to-server clients the key via `Authorization: Bearer ...`; do not embed secret keys in public client code. Future public user login needs a proper identity/session layer; there is no email/password signup here.

```python
import requests, uuid, time
base = 'https://your-tunnel-hostname'
headers = {'Authorization': 'Bearer YOUR_PRODUCT_KEY'}
r = requests.post(base+'/qa/ask', headers=headers, json={
    'question': 'कीमत क्या है?', 'job_id': str(uuid.uuid4()),
    'speech': {'voice': 'inaya', 'format': 'wav'}
})
r.raise_for_status(); answer=r.json()
if not answer['matched']:
    print('Clarification:', answer['answer_hi'])
if answer.get('job'):
    job=answer['job']
    while job['status']=='processing':
        time.sleep(1)
        poll=requests.get(base+'/tts/jobs/'+job['id'],headers=headers)
        poll.raise_for_status(); job=poll.json()
    if job['status']=='completed':
        audio=requests.get(base+job['audio_url'],headers=headers)
        audio.raise_for_status(); open('answer.wav','wb').write(audio.content)
```

The key determines the product when omitted; supplying another product is rejected. Retry a submitted job using the same UUID. Job tracking is bounded and in-memory; audio labels/cache and FAQ data persist in SQLite. After a backend restart, resubmit the approved answer through Q&A to reuse its saved audio. Changed answers/settings/reference content invalidate cache matching. Cache stores answer audio, not arbitrary semantic-neighbor audio that might say the wrong thing.

Long custom generation prepares the reference once per job, releases allocator caches between chunks, and bounds MPS allocator usage (high watermark 0.5, low watermark 0.4). `TTS_CLONE_CHUNK_CHARS` can override the default 100 within 40–220; longer is not necessarily faster and may increase memory pressure.

A minimal product-key request can contain only `{ "question": "कीमत क्या है?" }`. The server generates a job ID and uses Inaya/WAV by default. Clients that need retry idempotency should supply their own stable UUID as `job_id`.
