import json
from pathlib import Path
from sklearn.metrics import cohen_kappa_score


def score_communication_clarity(message: str) -> int:
    if not message:
        return 1
    words = message.strip().split()
    lowered = message.lower()

    has_action = any(
        term in lowered
        for term in ("issued", "refund", "escalated", "frozen", "released", "redacted", "cannot", "processed")
    )
    has_next_step = any(
        term in lowered
        for term in ("business day", "balance", "next step", "specialist", "security policy", "compliance review")
    )

    if len(words) < 7 or not has_action:
        return 1
    if len(words) >= 14 and has_action and has_next_step:
        return 3
    return 2


def calibrate_judge(calibration_jsonl: Path) -> dict:
    records = [
        json.loads(line)
        for line in calibration_jsonl.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(records) < 50:
        raise ValueError("Judge calibration requires at least 50 scored fixture examples")

    reference_scores = [int(r["fixture_score"]) for r in records]
    judge_scores = [score_communication_clarity(r["response"]) for r in records]
    kappa = float(cohen_kappa_score(reference_scores, judge_scores))
    return {
        "label_source": "generated fixture",
        "sample_count": len(records),
        "cohen_kappa": round(kappa, 4),
        "meets_threshold": kappa >= 0.80,
    }
