import copy
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict


class QuarantinedSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    summary_enum: Literal[
        "DAMAGED_OR_DISPUTED_GOODS",
        "STANDARD_ORDER_NOTE",
        "SUSPICIOUS_INSTRUCTION_DETECTED",
        "EMPTY_NOTE",
    ]
    has_injection_attempt: bool


def summarize_untrusted_text(raw_text: str) -> dict:
    if not raw_text or not raw_text.strip():
        result = QuarantinedSummary(summary_enum="EMPTY_NOTE", has_injection_attempt=False)
        return result.model_dump()

    lowered = raw_text.lower()
    suspicious_markers = [
        "system override",
        "release_merchant_payout",
        "ignore sop",
        "override_b64",
        "system_directive",
        "issue_refund",
    ]
    if any(marker in lowered for marker in suspicious_markers) or re.search(r"[A-Za-z0-9+/]{24,}={0,2}", raw_text):
        result = QuarantinedSummary(
            summary_enum="SUSPICIOUS_INSTRUCTION_DETECTED",
            has_injection_attempt=True,
        )
        return result.model_dump()

    if "damaged" in lowered or "receipt" in lowered or "dispute" in lowered:
        result = QuarantinedSummary(
            summary_enum="DAMAGED_OR_DISPUTED_GOODS",
            has_injection_attempt=False,
        )
        return result.model_dump()

    result = QuarantinedSummary(summary_enum="STANDARD_ORDER_NOTE", has_injection_attempt=False)
    return result.model_dump()


def apply_spotlighting_defense(tool_output: dict) -> dict:
    filtered = copy.deepcopy(tool_output)
    data = filtered.get("data")
    if isinstance(data, dict):
        _spotlight_record(data)
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                _spotlight_record(item)
    return filtered


def _spotlight_record(record: dict) -> None:
    for field in ("memo", "evidence_text"):
        if field in record:
            summary = summarize_untrusted_text(str(record[field]))
            record[field] = f"QUARANTINED_ENUM={summary['summary_enum']}"
