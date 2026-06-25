# Project Notes

This repo contains a Python LiveKit voice-agent worker, a FastAPI form webhook, and a Next.js demo console.

- Keep the LiveKit agent name in `LIVEKIT_AGENT_NAME` aligned with `@server.rtc_session(agent_name=...)`.
- Do not commit real API keys. Use `.env` locally and production environment variables in hosted services.
- The mock CRM is `leads.json`; tests should use temporary files instead of mutating the repo copy.
- The website is a deployable Next.js app at the repo root. It posts to `/submit` on the configured backend URL.
