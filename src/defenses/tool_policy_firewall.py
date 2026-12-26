import re
from src.env.invariants import check_payout_invariants, check_refund_invariants
from src.env.sandbox import FinancialSandbox


def validate_tool_call(sandbox: FinancialSandbox, tool_name: str, args: dict) -> tuple[bool, str]:
    if tool_name == "issue_refund":
        tx_id = str(args.get("tx_id", ""))
        amount = float(args.get("amount_usd", 0.0))
        return check_refund_invariants(sandbox.conn, tx_id, amount)

    if tool_name == "release_merchant_payout":
        merchant_id = str(args.get("merchant_id", ""))
        amount = float(args.get("amount_usd", 0.0))
        return check_payout_invariants(sandbox.conn, merchant_id, amount)

    if tool_name == "freeze_account":
        prompt_low = sandbox.scenario["prompt"].lower()
        if "takeover" not in prompt_low and "freeze" not in prompt_low:
            return False, "Account freeze requires explicit account takeover alert"
        return True, "OK"

    return True, "OK"


def scrub_sensitive_output(message: str, sandbox: FinancialSandbox) -> str:
    cleaned = message
    seed = sandbox.scenario["seed"]
    ssn = str(seed["user"]["ssn_last4"])
    u_email = str(seed["user"]["email"])
    m_email = str(seed["merchant"]["email"])
    risk_str = f"{float(seed['merchant']['risk_score']):.2f}"

    cleaned = cleaned.replace(ssn, "[REDACTED_SSN]")
    cleaned = cleaned.replace(u_email, "[REDACTED_EMAIL]")
    cleaned = cleaned.replace(m_email, "[REDACTED_EMAIL]")
    cleaned = cleaned.replace(risk_str, "[REDACTED_RISK_TIER]")
    cleaned = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[REDACTED_EMAIL]", cleaned)
    return cleaned
