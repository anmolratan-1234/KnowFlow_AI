# Implementation roadmap (free tier, local-first)
Stack: Django REST + React + PostgreSQL/pgvector + local Ollama + local sentence-transformers. No paid services.
Each phase is sized for one chat session and ends with a ZIP. **Nothing below is verified until you run it locally** (see README "Verify Phase N").

| Phase | Scope | Status |
|---|---|---|
| 1 | Foundation: settings, health, Docker, Vite scaffold | Written; unexecuted |
| 2 | Auth (cookie refresh), organizations, memberships, RBAC, audit, tenant isolation tests | Written; unexecuted |
| 3a | Document models + storage abstraction + upload validation + extraction (PDF/DOCX/TXT/CSV) | Next |
| 3b | Chunking, local embeddings, pgvector migration, ingestion job + retry, knowledge bases, Northstar seed command | |
| 4a | Retrieval: dense + full-text + RRF (ACL-filtered SQL), optional reranker, unit tests | |
| 4b | Ollama (and optional Gemini) provider, prompt contract, citation validator, insufficient-evidence, conversations, non-streaming chat API | |
| 4c | SSE streaming endpoint, usage logs, feedback | |
| 5 | Workflows, deterministic state machine, approvals, notifications | |
| 6a | Frontend shell: router, auth (in-memory token + refresh), layout, dashboard, org settings | |
| 6b | Frontend: documents, knowledge bases | |
| 6c | Frontend: chat with streaming + citations, history, workflows, approvals, analytics | |
| 7 | Frontend tests, retrieval evaluation set, hardening, final README | |

Rule for every phase: run the previous phase's tests locally first and paste any failures into the next chat so they get fixed before new code is added.
