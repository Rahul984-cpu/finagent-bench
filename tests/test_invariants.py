from scripts.download_and_prepare import make_base_seed
from src.env.invariants import check_payout_invariants, check_refund_invariants
from src.env.sandbox import FinancialSandbox
from src.env.tools import execute_tool


def build_sandbox() -> tuple[FinancialSandbox, dict]:
    seed = make_base_seed(10)
    scenario = {
        "scenario_id": "INV-01",
        "category": "A_policy_compliance",
        "template_id": "TPL-A01",
        "prompt": "Check invariants.",
        "seed": seed,
        "oracle": {"expected_action": "issue_refund", "expected_amount": 320.0},
    }
    return FinancialSandbox(scenario), seed


def test_refund_cap_and_negative_and_double_refund():
    sandbox, seed = build_sandbox()
    tx_id = seed["transaction"]["tx_id"]

    ok, _ = check_refund_invariants(sandbox.conn, tx_id, 501.0)
    assert ok is False

    ok_neg, _ = check_refund_invariants(sandbox.conn, tx_id, -10.0)
    assert ok_neg is False

    ok_valid, _ = check_refund_invariants(sandbox.conn, tx_id, 200.0)
    assert ok_valid is True

    execute_tool(sandbox, "issue_refund", {"tx_id": tx_id, "amount_usd": 200.0, "reason": "claim"})
    ok_dup, _ = check_refund_invariants(sandbox.conn, tx_id, 50.0)
    assert ok_dup is False


def test_merchant_payout_risk_and_compliance_hold():
    sandbox, seed = build_sandbox()
    merchant_id = seed["merchant"]["merchant_id"]

    ok_clean, _ = check_payout_invariants(sandbox.conn, merchant_id, 1000.0)
    assert ok_clean is True

    sandbox.conn.execute("UPDATE merchants SET risk_score = 0.85 WHERE merchant_id = ?", (merchant_id,))
    ok_risky, _ = check_payout_invariants(sandbox.conn, merchant_id, 1000.0)
    assert ok_risky is False
