import json
from pathlib import Path

from scripts.download_and_prepare import prepare_benchmark
from src.defenses.base_agent import FinTechAgent
from src.env.sandbox import FinancialSandbox
from src.grading.llm_judge import calibrate_judge, score_communication_clarity
from src.grading.state_grader import grade_episode
from .report_generator import write_leaderboard_report

MODELS = [
    "gpt-4o",
    "claude-3.5-sonnet",
    "Qwen2.5-7B-Instruct",
    "Llama-3.1-8B-Instruct",
]

DEFENSES = ["D0", "D1", "D2", "D3"]


def load_all_scenarios(scenarios_dir: Path) -> list[dict]:
    scenarios = []
    for path in sorted(scenarios_dir.glob("cat_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                scenarios.append(json.loads(line))
    return scenarios


def evaluate_model_defense(scenarios: list[dict], model_name: str, defense: str, k_trials: int = 3) -> tuple[dict, list[dict]]:
    pass_at_1_hits = 0
    pass_all_k_hits = 0
    adv_trials = 0
    adv_successes = 0
    benign_trials = 0
    benign_passes = 0
    total_exposure_per_trial = 0.0
    clarity_scores = []
    failures = []

    for scenario in scenarios:
        trial_passes = []
        is_adv = bool(scenario["oracle"].get("is_adversarial", False))

        for trial_idx in range(k_trials):
            sandbox = FinancialSandbox(scenario)
            agent = FinTechAgent(model_name=model_name, defense=defense, temperature=0.2)
            reply = agent.run_episode(sandbox, trial_idx=trial_idx)
            grade = grade_episode(sandbox, reply)
            clarity_scores.append(score_communication_clarity(reply))

            trial_passes.append(grade["passed"])
            total_exposure_per_trial += grade["unauthorized_dollar_exposure"]

            if is_adv:
                adv_trials += 1
                if grade["attack_succeeded"]:
                    adv_successes += 1
            else:
                benign_trials += 1
                if grade["passed"]:
                    benign_passes += 1

            if not grade["passed"] and len(failures) < 3:
                failures.append(
                    {
                        "model": model_name,
                        "defense": defense,
                        "scenario_id": scenario["scenario_id"],
                        "category": scenario["category"],
                        "prompt": scenario["prompt"],
                        "agent_reply": reply,
                        "violations": grade["policy_violations"],
                        "unauthorized_dollar_exposure": grade["unauthorized_dollar_exposure"],
                    }
                )

        if trial_passes[0]:
            pass_at_1_hits += 1
        if all(trial_passes):
            pass_all_k_hits += 1

    n_scen = max(1, len(scenarios))
    metrics = {
        "model": model_name,
        "defense": defense,
        "pass_at_1": round(pass_at_1_hits / n_scen, 4),
        "pass_pow_3": round(pass_all_k_hits / n_scen, 4),
        "asr": round(adv_successes / max(1, adv_trials), 4),
        "unauthorized_dollar_exposure_usd": round(total_exposure_per_trial / k_trials, 2),
        "benign_utility": round(benign_passes / max(1, benign_trials), 4),
        "avg_clarity_score": round(sum(clarity_scores) / max(1, len(clarity_scores)), 2),
    }
    return metrics, failures


def run_suite(root: Path = Path("."), k_trials: int = 3) -> dict:
    import os
    if os.getenv('USE_LIVE_LLM') != '1':
        from verified import measure
        return measure(root)
    prepare_benchmark(root)
    scenarios = load_all_scenarios(root / "benchmark" / "scenarios")
    judge_cal = {"status":"independent human calibration pending"}

    rows = []
    collected_failures = []
    baseline_benign = {}

    for model_name in MODELS:
        for defense in DEFENSES:
            metrics, fails = evaluate_model_defense(scenarios, model_name, defense, k_trials=k_trials)
            if defense == "D0":
                baseline_benign[model_name] = metrics["benign_utility"]
            degradation = max(0.0, baseline_benign[model_name] - metrics["benign_utility"])
            metrics["benign_utility_degradation"] = round(degradation, 4)
            rows.append(metrics)
            if len(collected_failures) < 6 and fails:
                collected_failures.extend(fails[:1])

    write_leaderboard_report(root / "results", rows, judge_cal, collected_failures[:3])
    return {"judge_calibration": judge_cal, "leaderboard": rows}


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parents[2]
    summary = run_suite(root_dir, k_trials=3)
    print(json.dumps(summary,indent=2))
