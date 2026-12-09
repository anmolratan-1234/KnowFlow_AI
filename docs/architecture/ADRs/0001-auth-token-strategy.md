# ADR 0001: Token strategy
Status: **Accepted** (implemented in Phase 2, not yet exercised against a running server).

Decision
- Access JWT: short-lived (JWT_ACCESS_MINUTES), returned in the JSON body, held **in memory** by the frontend (never localStorage).
- Refresh token: **HttpOnly cookie** `kf_refresh`, path-scoped to `/api/v1/auth/`, rotated on every refresh; the old token is blacklisted (simplejwt blacklist app).
- Local dev: `Secure=False`, `SameSite=Lax`, Vite proxy makes API calls same-origin. Demo/prod: `Secure=True`, `SameSite=None` (frontend and API are on different sites).
- CSRF: refresh/logout (the only cookie-authenticated endpoints) require the custom header `X-KnowFlow-Client: web`, which cross-site forms cannot send, plus a strict CORS allowlist. All other endpoints use Bearer auth, which is not CSRF-prone.
- Changing a password blacklists all outstanding refresh tokens, then issues a fresh session for the current device.
- Login/register/refresh/logout/password-change are throttled under the `auth` scope.

Trade-off: the frontend must call `/auth/refresh/` on page load to recover its in-memory access token.
