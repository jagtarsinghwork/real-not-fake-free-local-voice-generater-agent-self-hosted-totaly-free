# Public release checklist

**Private testing exception:** six reference WAV files are intentionally tracked in this private repository; see [Private voice references](PRIVATE_VOICE_REFERENCES.md). Remove them from published history before a public release.

This folder may not yet be a Git repository. Initialize and select files deliberately; inspect `git status`, `git diff --cached` and `git ls-files` before publishing. Do not blindly add the entire workspace. The existing `.gitignore` excludes models, environments, most recordings and outputs, data, frontend builds and environment secrets; exclusions do not remove files already tracked.

Publish application source, frontend source/lockfile, setup scripts, model hash manifests, tests, deployment examples and reviewed documentation/notices. Never publish recordings, custom references, generated personal audio, SQLite databases, actual environment files, keys or private audit reports. Remove any private paths or product details from documentation first. If a secret was ever committed, rotate it; deleting the file is insufficient.

Use a truthful description such as “Self-hosted Hindi TTS and product voice answers with React, semantic retrieval and consent-based voice references.” Relevant topics: hindi, text-to-speech, voice-cloning, self-hosted, react, fastapi, semantic-search. Do not imply upstream endorsement or guaranteed search ranking. Public `/about.html` includes a descriptive title and metadata; app and draft policies are not intended as search landing pages. Add canonical domain/social preview details only after choosing a real public domain.

Before launch: replace draft business/contact/jurisdiction fields, review model/build licenses and commercial voice consent, configure auth/TLS/CORS, test actual hardware and backup/deletion procedures. Preserve attribution. The MIT license applies only to first-party code. See COMMERCIAL_USE.md for paid-service limitations.

After editing `legal/*.md`, run `python3 scripts/build_public_pages.py`, then build the frontend. Include generated `frontend/public` pages in Git so Vercel needs no Python build step.
