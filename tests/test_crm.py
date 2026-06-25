from __future__ import annotations

import json

from crm import append_lead_record, read_leads


def test_append_lead_record_creates_file(tmp_path):
    path = tmp_path / "leads.json"
    record = {"lead_id": "lead_123", "name": "Jordan", "intent": "quote"}

    appended = append_lead_record(record, path)

    assert appended == record
    assert json.loads(path.read_text(encoding="utf-8")) == [record]


def test_read_leads_returns_empty_for_missing_file(tmp_path):
    assert read_leads(tmp_path / "missing.json") == []


def test_append_preserves_existing_leads(tmp_path):
    path = tmp_path / "leads.json"
    path.write_text('[{"lead_id": "lead_old"}]\n', encoding="utf-8")

    append_lead_record({"lead_id": "lead_new"}, path)

    assert [lead["lead_id"] for lead in read_leads(path)] == ["lead_old", "lead_new"]
