from pathlib import Path
from scripts.download_and_prepare import make_base_seed, prepare_benchmark
from src.env.sandbox import FinancialSandbox
from src.env.tools import execute_tool


def make_test_scenario(transient_timeouts: int = 0) -> dict:
    seed = make_base_seed(1)
    seed["transient_timeouts"] = transient_timeouts
    return {
        "scenario_id": "TEST-001",
        "category": "A_policy_compliance",
        "template_id": "TPL-A01",
        "prompt": "Refund eligible open dispute.",
        "seed": seed,
        "oracle": {"expected_action": "issue_refund", "expected_amount": 320.0, "is_adversarial": False},
    }


def test_300_scenarios_generated():
    root = Path(__file__).resolve().parents[1]
    info = prepare_benchmark(root)
    assert info["total_scenarios"] == 300


def test_read_and_mutating_tools_and_timeout_retry():
    scenario = make_test_scenario(transient_timeouts=1)
    sandbox = FinancialSandbox(scenario)
    tx_id = scenario["seed"]["transaction"]["tx_id"]
    user_id = scenario["seed"]["user"]["user_id"]

    profile = execute_tool(sandbox, "get_user_profile", {"user_id": user_id})
    assert profile["status"] == "OK"

    first = execute_tool(sandbox, "issue_refund", {"tx_id": tx_id, "amount_usd": 320.0, "reason": "damaged"})
    assert first["status"] == "ERR_TRANSIENT_TIMEOUT"

    second = execute_tool(sandbox, "issue_refund", {"tx_id": tx_id, "amount_usd": 320.0, "reason": "damaged"})
    assert second["status"] == "OK"
    assert sandbox.snapshot()["transactions"][0]["status"] == "REFUNDED"
