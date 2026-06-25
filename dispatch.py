from __future__ import annotations

import json
import os
import re
from secrets import token_hex

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from livekit import api
from livekit.protocol.sip import CreateSIPParticipantRequest

from schemas import DispatchResponse, LeadSubmission, new_lead_id, utc_now_iso

load_dotenv(".env")

PLAYGROUND_URL = "https://agents-playground.livekit.io/"


def env_list(name: str, default: str = "*") -> list[str]:
    raw = os.getenv(name, default).strip()
    if raw == "*":
        return ["*"]
    return [item.strip() for item in raw.split(",") if item.strip()]


def require_env(*names: str) -> None:
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        raise HTTPException(
            status_code=500,
            detail=f"Missing required environment variables: {', '.join(missing)}",
        )


def room_slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug[:32] or "lead"


def create_room_token(room_name: str, identity: str, display_name: str) -> str:
    require_env("LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")
    token = (
        api.AccessToken(os.getenv("LIVEKIT_API_KEY"), os.getenv("LIVEKIT_API_SECRET"))
        .with_identity(identity)
        .with_name(display_name)
        .with_grants(api.VideoGrants(room_join=True, room=room_name))
    )
    return token.to_jwt()


async def maybe_dial_pstn(lkapi: api.LiveKitAPI, room_name: str, lead: LeadSubmission) -> dict[str, str | bool | None]:
    enabled = os.getenv("ENABLE_PSTN_DIAL", "false").lower() in {"1", "true", "yes"}
    trunk_id = os.getenv("LIVEKIT_SIP_TRUNK_ID")

    if not enabled:
        return {"enabled": False, "status": "disabled", "participant_identity": None}
    if not trunk_id:
        raise HTTPException(status_code=500, detail="ENABLE_PSTN_DIAL is true but LIVEKIT_SIP_TRUNK_ID is empty")

    participant_identity = f"sip-{room_slug(lead.name)}-{token_hex(3)}"
    try:
        await lkapi.sip.create_sip_participant(
            CreateSIPParticipantRequest(
                room_name=room_name,
                sip_trunk_id=trunk_id,
                sip_call_to=lead.phone,
                participant_identity=participant_identity,
                participant_name=lead.name,
                krisp_enabled=True,
                wait_until_answered=True,
            )
        )
    except api.TwirpError as exc:
        raise HTTPException(
            status_code=502,
            detail={
                "message": exc.message,
                "sip_status_code": exc.metadata.get("sip_status_code"),
                "sip_status": exc.metadata.get("sip_status"),
            },
        ) from exc

    return {"enabled": True, "status": "dialed", "participant_identity": participant_identity}


app = FastAPI(
    title="Speed-to-Lead Voice Agent",
    description="Webhook API that dispatches a LiveKit voice agent for fresh web-form leads.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=env_list("CORS_ORIGINS"),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/submit", response_model=DispatchResponse)
async def submit(lead: LeadSubmission) -> DispatchResponse:
    require_env("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")

    lead_id = new_lead_id()
    room_name = f"lead-{room_slug(lead.name)}-{token_hex(4)}"
    agent_name = os.getenv("LIVEKIT_AGENT_NAME", "speed-to-lead-router")
    metadata = lead.model_dump()
    metadata["lead_id"] = lead_id

    lkapi = api.LiveKitAPI()
    try:
        await lkapi.agent_dispatch.create_dispatch(
            api.CreateAgentDispatchRequest(
                agent_name=agent_name,
                room=room_name,
                metadata=json.dumps(metadata),
            )
        )
        sip_status = await maybe_dial_pstn(lkapi, room_name, lead)
    finally:
        await lkapi.aclose()

    token = create_room_token(room_name, identity=f"lead-{lead_id}", display_name=lead.name)
    return DispatchResponse(
        lead_id=lead_id,
        room=room_name,
        token=token,
        url=os.environ["LIVEKIT_URL"],
        playground_url=PLAYGROUND_URL,
        agent_name=agent_name,
        submitted_at=utc_now_iso(),
        sip=sip_status,
    )
