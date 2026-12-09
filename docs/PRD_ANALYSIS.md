# PRD analysis: gaps and conflicts
1. PRD names `apps/ai_engine/` and `knowledge`; the brief uses top-level `ai/` and `knowledge_bases`. Followed the brief; behaviour unchanged.
2. PRD has no separate `approvals` app (inside workflows); the brief lists one. Followed the brief; model names stay per the PRD.
3. Token storage: PRD prefers HttpOnly cookies; see ADR 0001.
4. Celery vs public demo (no free always-on worker): see ADR 0002.
5. Demo corpus differs slightly (PRD: Onboarding_Checklist.csv; brief: Onboarding Guide). Plan: include both.
6. `document_access` is per-user only; team/group ACL semantics are undefined. Decide in Phase 3.
7. Leave-request step schema and manager-assignment rule are unspecified. Decide in Phase 5.
8. Channels not needed: SSE works with Django streaming responses under ASGI.
9. PRD targets R2 storage; a local filesystem adapter is needed for the no-paid-services local profile.
