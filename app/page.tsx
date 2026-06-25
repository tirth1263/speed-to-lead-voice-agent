"use client";

import { FormEvent, useMemo, useState } from "react";
import {
  AlertTriangle,
  Bot,
  CalendarClock,
  CheckCircle2,
  Copy,
  DatabaseZap,
  ExternalLink,
  PhoneCall,
  RadioTower,
  RotateCcw,
  Send,
  UserRound
} from "lucide-react";

type LeadForm = {
  name: string;
  phone: string;
  email: string;
  message: string;
  source: string;
};

type SubmitResponse = {
  lead_id: string;
  room: string;
  token: string;
  url: string;
  playground_url: string;
  agent_name: string;
  submitted_at: string;
  sip: Record<string, string | boolean | null>;
};

const initialLead: LeadForm = {
  name: "Jordan",
  phone: "+15551234567",
  email: "jordan@example.com",
  message: "Leaky pipe under the kitchen sink and water is spreading.",
  source: "website"
};

const stages = [
  { label: "Form", value: "POST /submit", Icon: Send },
  { label: "Room", value: "LiveKit dispatch", Icon: RadioTower },
  { label: "Voice", value: "Deepgram, Nebius, Cartesia", Icon: Bot },
  { label: "Route", value: "Quote, Schedule, Emergency", Icon: CalendarClock },
  { label: "CRM", value: "leads.json", Icon: DatabaseZap }
];
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

function endpointFrom(baseUrl: string) {
  const trimmed = baseUrl.trim().replace(/\/$/, "");
  return trimmed ? `${trimmed}/submit` : "";
}

export default function Home() {
  const [apiBaseUrl, setApiBaseUrl] = useState(process.env.NEXT_PUBLIC_API_BASE_URL ?? "");
  const [lead, setLead] = useState<LeadForm>(initialLead);
  const [response, setResponse] = useState<SubmitResponse | null>(null);
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [copied, setCopied] = useState("");

  const endpoint = useMemo(() => endpointFrom(apiBaseUrl), [apiBaseUrl]);
  const curlCommand = useMemo(
    () =>
      `curl -X POST ${endpoint || "https://your-api.example.com/submit"} \\
  -H "Content-Type: application/json" \\
  -d '${JSON.stringify(lead)}'`,
    [endpoint, lead]
  );

  async function copyText(value: string, label: string) {
    await navigator.clipboard.writeText(value);
    setCopied(label);
    window.setTimeout(() => setCopied(""), 1600);
  }

  async function submitLead(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setResponse(null);

    if (!endpoint) {
      setError("Add a deployed FastAPI backend URL before dispatching.");
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(lead)
      });

      if (!result.ok) {
        const body = await result.text();
        throw new Error(body || `Request failed with ${result.status}`);
      }

      setResponse((await result.json()) as SubmitResponse);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Dispatch failed.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="shell">
      <nav className="topbar" aria-label="Project">
        <a className="brand" href="https://github.com/tirth1263/speed-to-lead-voice-agent">
          <PhoneCall size={20} />
          <span>Speed-to-Lead Voice Agent</span>
        </a>
        <div className="topbar-actions">
          <a href="https://agents-playground.livekit.io/" target="_blank" rel="noreferrer">
            <ExternalLink size={18} />
            Playground
          </a>
          <a href="https://github.com/tirth1263" target="_blank" rel="noreferrer">
            GitHub
          </a>
        </div>
      </nav>

      <section className="intro-band">
        <div className="intro-copy">
          <p className="eyebrow">LiveKit Agents + Nebius LLM</p>
          <h1>Speed-to-Lead Voice Agent</h1>
          <p>
            Submit a fresh web lead, dispatch the voice agent into a LiveKit room, route the
            request, qualify the caller, and log the outcome to a mock CRM.
          </p>
          <div className="metric-row" aria-label="Pipeline summary">
            <span>Instant dispatch</span>
            <span>Intent routing</span>
            <span>CRM logging</span>
          </div>
        </div>
        <img
          src={`${basePath}/voice-agent-ops.png`}
          width={960}
          height={540}
          alt="Operational visual of a phone waveform routed into quote, schedule, emergency, and CRM lanes"
          className="ops-visual"
        />
      </section>

      <section className="stage-strip" aria-label="Pipeline">
        {stages.map(({ label, value, Icon }) => (
          <div className="stage" key={label}>
            <Icon size={20} />
            <span>{label}</span>
            <strong>{value}</strong>
          </div>
        ))}
      </section>

      <section className="console-grid">
        <form className="panel lead-panel" onSubmit={submitLead}>
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Webhook</p>
              <h2>Lead Intake</h2>
            </div>
            <button
              className="icon-button"
              type="button"
              title="Reset form"
              aria-label="Reset form"
              onClick={() => setLead(initialLead)}
            >
              <RotateCcw size={18} />
            </button>
          </div>

          <label className="field full">
            <span>Backend URL</span>
            <input
              value={apiBaseUrl}
              onChange={(event) => setApiBaseUrl(event.target.value)}
              placeholder="https://your-fastapi-service.example.com"
            />
          </label>

          <div className="field-row">
            <label className="field">
              <span>Name</span>
              <input
                value={lead.name}
                onChange={(event) => setLead({ ...lead, name: event.target.value })}
                required
              />
            </label>
            <label className="field">
              <span>Phone</span>
              <input
                value={lead.phone}
                onChange={(event) => setLead({ ...lead, phone: event.target.value })}
                required
              />
            </label>
          </div>

          <div className="field-row">
            <label className="field">
              <span>Email</span>
              <input
                value={lead.email}
                type="email"
                onChange={(event) => setLead({ ...lead, email: event.target.value })}
              />
            </label>
            <label className="field">
              <span>Source</span>
              <input
                value={lead.source}
                onChange={(event) => setLead({ ...lead, source: event.target.value })}
              />
            </label>
          </div>

          <label className="field full">
            <span>Message</span>
            <textarea
              value={lead.message}
              onChange={(event) => setLead({ ...lead, message: event.target.value })}
              required
            />
          </label>

          <div className="button-row">
            <button className="primary-button" type="submit" disabled={isSubmitting}>
              <Send size={18} />
              {isSubmitting ? "Dispatching" : "Dispatch Agent"}
            </button>
            <button
              className="secondary-button"
              type="button"
              onClick={() => copyText(curlCommand, "curl")}
            >
              <Copy size={18} />
              {copied === "curl" ? "Copied" : "Copy curl"}
            </button>
          </div>
        </form>

        <section className="panel result-panel" aria-label="Dispatch result">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Room Output</p>
              <h2>LiveKit Join Details</h2>
            </div>
            {response ? <CheckCircle2 className="success-icon" size={24} /> : <UserRound size={24} />}
          </div>

          {error ? (
            <div className="notice error">
              <AlertTriangle size={20} />
              <span>{error}</span>
            </div>
          ) : null}

          <div className="result-list">
            <ResultRow label="Room" value={response?.room ?? "Waiting for dispatch"} />
            <ResultRow label="Agent" value={response?.agent_name ?? "speed-to-lead-router"} />
            <ResultRow label="LiveKit URL" value={response?.url ?? "Returned by /submit"} />
            <ResultRow
              label="Token"
              value={response?.token ? `${response.token.slice(0, 38)}...` : "Returned by /submit"}
            />
          </div>

          <div className="button-row">
            <a
              className={`primary-button ${response ? "" : "disabled-link"}`}
              href={response?.playground_url ?? "https://agents-playground.livekit.io/"}
              target="_blank"
              rel="noreferrer"
              aria-disabled={!response}
            >
              <ExternalLink size={18} />
              Open Playground
            </a>
            <button
              className="secondary-button"
              type="button"
              disabled={!response}
              onClick={() => response && copyText(JSON.stringify(response, null, 2), "response")}
            >
              <Copy size={18} />
              {copied === "response" ? "Copied" : "Copy JSON"}
            </button>
          </div>

          <pre className="code-block">{response ? JSON.stringify(response, null, 2) : curlCommand}</pre>
        </section>
      </section>
    </main>
  );
}

function ResultRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="result-row">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
