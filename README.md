# Speed-to-Lead Voice Agent

A production-shaped voice AI demo that calls a lead the moment they submit a form, routes the conversation to the right specialist, qualifies the request, and writes the outcome to a mock CRM.

This project recreates the Vapi-style "Squad" handoff pattern with **LiveKit Agents**, **Deepgram STT**, **Nebius Token Factory / Nebius AI Studio LLM inference**, **Cartesia TTS**, and a **FastAPI** webhook. It also includes a polished deployable website for submitting leads and opening the generated LiveKit room in the Agents Playground.

> Published website: [https://tirth1263.github.io/speed-to-lead-voice-agent/](https://tirth1263.github.io/speed-to-lead-voice-agent/)

## What It Does

- Accepts a form submission at `POST /submit`.
- Creates a unique LiveKit room within seconds.
- Explicitly dispatches the `speed-to-lead-router` agent into that room.
- Passes the form payload as LiveKit job metadata so the agent greets the lead by name.
- Routes intent to `quote`, `schedule`, or `emergency`.
- Hands off to a specialist agent by returning a new `Agent` from a LiveKit function tool.
- Qualifies address, problem, severity, preferred timing, and notes.
- Appends the completed lead to `leads.json` as a mock CRM record.
- Returns a LiveKit room, token, URL, and Playground link for testing.

## Pipeline

```text
form POST  ->  FastAPI dispatch  ->  LiveKit room
                                      |
               Deepgram STT -> Nebius LLM -> Cartesia TTS
                                      |
                    Router -> {Quote | Schedule | Emergency}
                                      |
                                  leads.json
```

## Architecture

| Layer | File | Responsibility |
| --- | --- | --- |
| Website | `app/page.tsx` | Lead intake console that posts to a deployed FastAPI backend |
| Webhook API | `dispatch.py` | Validates lead data, creates a LiveKit dispatch, returns room token |
| Voice worker | `agent.py` | Runs the LiveKit AgentServer and multi-agent handoff flow |
| Mock CRM | `crm.py` | Reads and appends records to `leads.json` |
| Schemas | `schemas.py` | Pydantic request/response models and IDs |

## Install

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env
```

Fill in `.env`:

```env
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=...
LIVEKIT_API_SECRET=...
DEEPGRAM_API_KEY=...
NEBIUS_API_KEY=...
CARTESIA_API_KEY=...
```

## Run Locally

Start the agent worker in one terminal:

```bash
python agent.py dev
```

Start the FastAPI webhook in another terminal:

```bash
uvicorn dispatch:app --reload --port 8000
```

Trigger a lead:

```bash
curl -X POST http://localhost:8000/submit \
  -H "Content-Type: application/json" \
  -d '{"name":"Jordan","phone":"+15551234567","message":"leaky pipe"}'
```

The response includes a `room`, `url`, and `token`. Open the [LiveKit Agents Playground](https://agents-playground.livekit.io/) and paste the URL and token to join the room and talk to the agent.

## Website

Install and run the Next.js console:

```bash
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_BASE_URL` to your deployed FastAPI service URL. The published website remains frontend-only and can target any backend environment you deploy.

For GitHub Pages export:

```bash
npm run build:pages
```

## Real Phone Calls

The default project returns a room token for the LiveKit Agents Playground. To place actual outbound PSTN calls:

1. Create a LiveKit outbound SIP trunk, for example with Twilio.
2. Set `ENABLE_PSTN_DIAL=true`.
3. Set `LIVEKIT_SIP_TRUNK_ID=ST_xxxx`.
4. Submit a lead with a valid E.164 phone number.

When enabled, `dispatch.py` calls `create_sip_participant` after `agent_dispatch.create_dispatch`, dialing the lead into the same room.

## Deployment Notes

The backend and worker are separate processes:

- API process: `uvicorn dispatch:app --host 0.0.0.0 --port $PORT`
- Agent process: `python agent.py start`

The included `Dockerfile` and `docker-compose.yml` are ready for container-based deployment. In production, store API keys in your hosting provider's secret manager and mount durable storage or replace `leads.json` with a real CRM integration.

## Environment Variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `LIVEKIT_URL` | Yes | LiveKit Cloud WebSocket URL |
| `LIVEKIT_API_KEY` | Yes | Server API key for dispatch and token minting |
| `LIVEKIT_API_SECRET` | Yes | Server API secret for dispatch and token minting |
| `LIVEKIT_AGENT_NAME` | No | Dispatch name, defaults to `speed-to-lead-router` |
| `DEEPGRAM_API_KEY` | Yes | Speech-to-text provider key |
| `NEBIUS_API_KEY` | Yes | Nebius LLM provider key |
| `NEBIUS_MODEL` | No | Defaults to `meta-llama/Meta-Llama-3.1-70B-Instruct` |
| `CARTESIA_API_KEY` | Yes | Text-to-speech provider key |
| `CARTESIA_VOICE_ID` | No | Cartesia voice ID |
| `CRM_FILE` | No | Mock CRM JSON path, defaults to `leads.json` |
| `CORS_ORIGINS` | No | Comma-separated website origins |
| `NEXT_PUBLIC_API_BASE_URL` | No | Website target API base URL |
| `ENABLE_PSTN_DIAL` | No | Enables optional SIP dialing |
| `LIVEKIT_SIP_TRUNK_ID` | PSTN only | LiveKit outbound trunk ID |

## Why This Project Is Useful

Speed-to-lead matters because high-intent leads cool off quickly. This repo demonstrates the core automation pattern behind fast response teams: immediate contact, conversational triage, clean routing, structured qualification, and CRM persistence. It is small enough to understand in an afternoon, but it uses the same boundaries you would keep in a real deployment.

## Roadmap

- Replace `leads.json` with HubSpot, Salesforce, or Airtable.
- Add SMS fallback when the call is unanswered.
- Add call summaries and transcripts to the CRM record.
- Add specialist calendars for appointment booking.
- Add human warm transfer for emergency escalation.

## License

MIT
