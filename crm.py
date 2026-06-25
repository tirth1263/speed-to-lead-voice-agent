from __future__ import annotations

import json
import os
from pathlib import Path
from threading import Lock
from typing import Any

_crm_lock = Lock()


def crm_path() -> Path:
    return Path(os.getenv("CRM_FILE", "leads.json"))


def read_leads(path: Path | None = None) -> list[dict[str, Any]]:
    target = path or crm_path()
    if not target.exists():
        return []

    raw = target.read_text(encoding="utf-8").strip()
    if not raw:
        return []

    data = json.loads(raw)
    if not isinstance(data, list):
        raise ValueError(f"{target} must contain a JSON list")
    return data


def append_lead_record(record: dict[str, Any], path: Path | None = None) -> dict[str, Any]:
    target = path or crm_path()
    target.parent.mkdir(parents=True, exist_ok=True)

    with _crm_lock:
        leads = read_leads(target)
        leads.append(record)
        target.write_text(json.dumps(leads, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return record
