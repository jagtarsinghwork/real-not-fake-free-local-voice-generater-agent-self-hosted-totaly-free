# Privacy Notice — operator draft

**DRAFT — fill operator identity, contact details and actual hosting practices before public launch.** This describes the current code and distinguishes it from a future hosted subscription service.

## Who operates the deployment

Controller/operator: [LEGAL BUSINESS / OWNER NAME]. Country/address: [COUNTRY / ADDRESS]. Privacy contact: [PRIVACY EMAIL]. Effective date: [EFFECTIVE DATE]. The upstream model developers are not automatically the operator of your deployment.

## Information handled by the current application

- Text submitted for speech, generated audio, descriptive labels, voice settings and cache metadata are stored on the backend in local files and SQLite.
- Approved FAQ questions, aliases, Hindi answers, embeddings and product IDs are stored on that backend.
- Reference recordings placed in its recordings folder remain there until the operator removes them; temporary audio snippets can be created during synthesis.
- Product API keys are displayed once at creation and stored as hashes. Key IDs, labels, product scope and creation time are retained for access control.
- The browser stores the chosen backend URL in local storage, and an entered admin key plus pending-job tracking in session storage. These remain accessible to that browser profile/session. Document preview text stays in the page's memory unless saved as an approved answer.
- PDF/Markdown/text extraction sends the file to the configured backend for processing. The current extraction endpoint does not save the original upload; reviewed answers are stored only after saving. Encrypted/scanned PDFs are not OCR processed.
- Runtime jobs hold request metadata in memory. Server, proxy and hosting logs may record IP addresses, request paths, times and errors according to deployment settings. The application does not deliberately add raw incoming Q&A questions to a permanent conversation-history table, but operators must check all logging layers.

## Purpose and model processing

Information is used to generate requested audio, retrieve approved answers, reuse matching audio, manage access and diagnose operation. The shipped inference pipeline does not train/fine-tune models on user content. This is a statement about current code, not permission for an operator to introduce additional training without an appropriate basis and notice.

Local inference means inference on the configured backend machine. When a visitor uses a remotely hosted backend, their data travels to that operator's machine; it does not stay entirely on the visitor's device. The current pipeline does not call a paid external inference API. Initial installation downloads models/packages from upstream hosts; those hosts receive ordinary download/network metadata. Hosting providers may handle traffic and logs.

## Hosting, transfers and providers

Actual backend location: [LOCATION]. Frontend provider: [PROVIDER OR SELF-HOSTED]. Tunnel/CDN provider: [PROVIDER OR NONE]. Payment processor: [NOT IMPLEMENTED / ACTUAL PROVIDER]. Describe subprocessors, applicable transfer arrangements and their roles before launch. If using Vercel/Cloudflare, identify them accurately; do not promise that third parties never process network metadata.

## Retention and deletion

The code does not implement a universal automatic retention period. Audio, references, FAQ records and cache entries persist until removed by the operator; backups may retain copies. Current job tracking is bounded and normally lost on restart. Set actual periods for each data type and backups here: [RETENTION SCHEDULE]. Provide an operational process for access, correction, export, deletion and applicable objections/withdrawal: [REQUEST PROCESS AND RESPONSE WINDOW]. Removing a source recording alone does not delete already-generated audio or backups.

## Security and rights

Use HTTPS for hosted access, strong admin credentials, scoped app keys, access reviews and tested backups/deletion procedures. These measures reduce risk but do not guarantee security. The current project is not a certified public multi-tenant service. Users may have rights under laws applicable to the operator and their location; explain those rights, legal bases and complaint channels after jurisdiction-specific review. Contact [PRIVACY EMAIL].

## Children and sensitive information

Do not submit secrets or unnecessary sensitive personal information. This draft does not clear processing of children's voices/data or sensitive data at scale. The operator must define eligibility and obtain any legally required permissions before such use. Changes to this notice will be announced through [NOTICE METHOD].
