from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from typing import Any

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import Agent, AgentServer, AgentSession, RunContext, function_tool
from livekit.plugins import cartesia, deepgram, openai

from crm import append_lead_record
from schemas import new_lead_id, utc_now_iso

load_dotenv(".env")

AGENT_NAME = os.getenv("LIVEKIT_AGENT_NAME", "speed-to-lead-router")


@dataclass
class LeadState:
    lead_id: str
    name: str
    phone: str
    message: str
    email: str | None = None
    source: str = "website"
    intent: str | None = None
    address: str | None = None
    problem: str | None = None
    severity: str | None = None
    preferred_time: str | None = None
    notes: list[str] = field(default_factory=list)

    @classmethod
    def from_metadata(cls, metadata: dict[str, Any]) -> "LeadState":
        return cls(
            lead_id=metadata.get("lead_id") or new_lead_id(),
            name=metadata.get("name", "there"),
            phone=metadata.get("phone", ""),
            message=metadata.get("message", ""),
            email=metadata.get("email"),
            source=metadata.get("source", "website"),
        )

    def to_crm_record(self, *, summary: str, next_step: str) -> dict[str, Any]:
        record = asdict(self)
        record.update(
            {
                "summary": summary,
                "next_step": next_step,
                "status": "qualified",
                "logged_at": utc_now_iso(),
            }
        )
        return record


class RouterAgent(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "You are the speed-to-lead router for a home-services company. "
                "Confirm the lead's name and reason for submitting the form. "
                "Classify the request as quote, schedule, or emergency. "
                "Use exactly one handoff tool once the intent is clear. "
                "Keep responses short, natural, and phone-call friendly."
            )
        )

    @function_tool()
    async def route_to_quote(self, context: RunContext[LeadState]):
        """Transfer to the quote specialist when the lead wants pricing or an estimate."""
        context.userdata.intent = "quote"
        return QuoteAgent(chat_ctx=self.chat_ctx.copy(exclude_instructions=True)), "Routing to quotes."

    @function_tool()
    async def route_to_schedule(self, context: RunContext[LeadState]):
        """Transfer to scheduling when the lead wants an appointment or visit."""
        context.userdata.intent = "schedule"
        return ScheduleAgent(chat_ctx=self.chat_ctx.copy(exclude_instructions=True)), "Routing to scheduling."

    @function_tool()
    async def route_to_emergency(self, context: RunContext[LeadState]):
        """Transfer to emergency triage when the issue is urgent or safety critical."""
        context.userdata.intent = "emergency"
        return EmergencyAgent(chat_ctx=self.chat_ctx.copy(exclude_instructions=True)), "Routing to emergency triage."


class SpecialistAgent(Agent):
    intent: str = "quote"
    role_label: str = "specialist"

    def __init__(self, *, instructions: str, **kwargs: Any) -> None:
        super().__init__(instructions=instructions, **kwargs)

    async def on_enter(self) -> None:
        lead = self.session.userdata
        await self.session.generate_reply(
            instructions=(
                f"Introduce yourself as the {self.role_label}. "
                f"Tell {lead.name} you already have their form note: {lead.message}. "
                "Ask only the next most useful qualifying question."
            )
        )

    @function_tool()
    async def capture_lead_details(
        self,
        context: RunContext[LeadState],
        address: str,
        problem: str,
        severity: str,
        preferred_time: str | None = None,
        note: str | None = None,
    ) -> str:
        """Capture the qualified lead details before finalizing the CRM record."""
        lead = context.userdata
        lead.intent = self.intent
        lead.address = address
        lead.problem = problem
        lead.severity = severity
        lead.preferred_time = preferred_time
        if note:
            lead.notes.append(note)
        return "Lead details captured. Finalize the lead when you have enough information."

    @function_tool()
    async def finalize_lead(
        self,
        context: RunContext[LeadState],
        summary: str,
        next_step: str,
    ) -> dict[str, str]:
        """Append the qualified lead to leads.json and end the call gracefully."""
        lead = context.userdata
        lead.intent = lead.intent or self.intent
        record = append_lead_record(lead.to_crm_record(summary=summary, next_step=next_step))
        await self.session.generate_reply(
            instructions=(
                f"Tell {lead.name} the request is logged. Confirm the next step: {next_step}. "
                "Close warmly in one sentence."
            )
        )
        self.session.shutdown(drain=True)
        return {"status": "logged", "lead_id": record["lead_id"]}


class QuoteAgent(SpecialistAgent):
    intent = "quote"
    role_label = "quote specialist"

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(
            instructions=(
                "You qualify quote requests. Collect the service address, problem, severity, "
                "and any access notes. Explain that pricing depends on inspection details. "
                "Use capture_lead_details, then finalize_lead."
            ),
            **kwargs,
        )


class ScheduleAgent(SpecialistAgent):
    intent = "schedule"
    role_label = "scheduling specialist"

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(
            instructions=(
                "You qualify scheduling requests. Collect the service address, the work needed, "
                "severity, and preferred appointment window. Use capture_lead_details, then finalize_lead."
            ),
            **kwargs,
        )


class EmergencyAgent(SpecialistAgent):
    intent = "emergency"
    role_label = "emergency specialist"

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(
            instructions=(
                "You handle emergency triage. First ask whether anyone is in immediate danger. "
                "Collect address, issue, severity, and whether the customer can safely wait. "
                "If there is danger, tell them to call local emergency services. "
                "Use capture_lead_details, then finalize_lead with the fastest next step."
            ),
            **kwargs,
        )


def build_session(lead: LeadState) -> AgentSession[LeadState]:
    return AgentSession[LeadState](
        userdata=lead,
        stt=deepgram.STT(
            model=os.getenv("DEEPGRAM_MODEL", "nova-3"),
            language=os.getenv("DEEPGRAM_LANGUAGE", "en-US"),
        ),
        llm=openai.LLM.with_nebius(
            model=os.getenv("NEBIUS_MODEL", "meta-llama/Meta-Llama-3.1-70B-Instruct"),
            temperature=0.2,
        ),
        tts=cartesia.TTS(
            model=os.getenv("CARTESIA_MODEL", "sonic-3"),
            voice=os.getenv("CARTESIA_VOICE_ID", "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"),
        ),
    )


server = AgentServer()


@server.rtc_session(agent_name=AGENT_NAME)
async def speed_to_lead_agent(ctx: agents.JobContext) -> None:
    metadata = json.loads(ctx.job.metadata or "{}")
    lead = LeadState.from_metadata(metadata)
    ctx.log_context_fields = {"lead_id": lead.lead_id, "room": ctx.room.name}

    session = build_session(lead)
    await session.start(room=ctx.room, agent=RouterAgent())
    await session.generate_reply(
        instructions=(
            f"Greet {lead.name} by name. Say you are calling about their form submission: "
            f"{lead.message}. Confirm this is still a good time, then classify the request."
        )
    )


if __name__ == "__main__":
    agents.cli.run_app(server)
