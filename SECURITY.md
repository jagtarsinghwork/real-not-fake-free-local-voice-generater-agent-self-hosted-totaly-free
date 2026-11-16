# Security and deployment

Default use is local testing. Before exposing the backend, configure a strong `TTS_API_KEY`, `TTS_PUBLIC=1`, exact CORS origins, HTTPS and `--no-proxy-headers`. Use one backend worker. Keep product keys in your application's server. Product keys grant scoped Q&A access, not administration; rotate/revoke keys if disclosed.

Public subscription use needs additional quotas, abuse controls, billing, retention/deletion operations and monitoring. Document extraction is bounded and runs in a subprocess but is not a full hostile-file sandbox. Do not treat model or document content as executable instructions.

Do not post secrets, voice recordings or personal data in public issues. A private security contact is not configured yet; the operator must provide one before public launch. Updates and licensing review remain operator responsibilities.
