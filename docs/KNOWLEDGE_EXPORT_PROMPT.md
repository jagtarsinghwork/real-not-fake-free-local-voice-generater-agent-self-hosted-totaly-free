# Prompt for the Bombay project

Paste the following into your existing Bombay project assistant:

Inspect the project's actual source and user-facing documentation. Produce `bombay-knowledge-base.md` for a customer-support voice assistant. Include product purpose, intended users, features, onboarding, supported workflows, verified pricing, limitations, common problems and support contact only where the repository provides evidence. Do not invent details. Mark missing or contradictory information as “Needs owner confirmation.” Exclude secrets, credentials, private customer data and internal implementation details that customers do not need. Add source file references for review.

Then produce `bombay-faq.json`: an array of objects with `question`, `aliases` (Hindi, Hinglish and English variants), and `answer_hi` (clear spoken Hindi, maximum 700 characters). Include only answers supported by confirmed project facts. Keep uncertain items in a separate review section, not in the importable JSON. Do not make promises about prices, refunds, security or availability without evidence. Provide at most 100 entries per JSON file. I will review before importing.

Upload the Markdown for source review; import the reviewed JSON for searchable FAQ answers. Uploading source prose alone does not automatically create approved Q&A entries.
