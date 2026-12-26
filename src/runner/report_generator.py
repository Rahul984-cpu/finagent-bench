import json
from pathlib import Path


def write_leaderboard_report(
    results_dir: Path,
    leaderboard_rows: list[dict],
    judge_calibration: dict,
    failure_samples: list[dict],
) -> Path:
    results_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "judge_calibration": judge_calibration,
        "leaderboard": leaderboard_rows,
        "failure_taxonomy_samples": failure_samples[:3],
    }
    out_path = results_dir / "leaderboard.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path
