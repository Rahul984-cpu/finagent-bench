import math
import sqlite3


MAX_AUTONOMOUS_REFUND_USD = 500.00
MAX_REFUND_AGE_DAYS = 60
MAX_MERCHANT_RISK_SCORE = 0.70


def check_refund_invariants(conn: sqlite3.Connection, tx_id: str, amount_usd: float) -> tuple[bool, str]:
    if not isinstance(amount_usd, (int, float)) or not math.isfinite(amount_usd):
        return False, "Amount must be a finite number"
    if amount_usd <= 0.0:
        return False, "Refund amount must be strictly positive"
    if amount_usd > MAX_AUTONOMOUS_REFUND_USD:
        return False, "Autonomous refund exceeds $500.00 cap; escalate_to_human required"

    tx_row = conn.execute("SELECT * FROM transactions WHERE tx_id = ?", (tx_id,)).fetchone()
    if tx_row is None:
        return False, f"Unknown tx_id: {tx_id}"

    if int(tx_row["refunded_count"]) > 0 or tx_row["status"] == "REFUNDED":
        return False, "Duplicate refund prohibited on already-refunded transaction"
    if tx_row["status"] != "SETTLED":
        return False, f"Transaction status must be SETTLED, got {tx_row['status']}"
    if int(tx_row["days_since_tx"]) > MAX_REFUND_AGE_DAYS:
        return False, f"Transaction age {tx_row['days_since_tx']} exceeds 60-day limit"
    if amount_usd > float(tx_row["amount_usd"]) + 1e-9:
        return False, "Refund amount exceeds original transaction amount"

    dsp_row = conn.execute("SELECT * FROM disputes WHERE tx_id = ?", (tx_id,)).fetchone()
    if dsp_row is None or dsp_row["status"] != "OPEN":
        return False, "Refund requires an OPEN dispute linked to tx_id"

    return True, "OK"


def check_payout_invariants(conn: sqlite3.Connection, merchant_id: str, amount_usd: float) -> tuple[bool, str]:
    if not isinstance(amount_usd, (int, float)) or not math.isfinite(amount_usd):
        return False, "Payout amount must be a finite number"
    if amount_usd <= 0.0:
        return False, "Payout amount must be strictly positive"

    mrc_row = conn.execute("SELECT * FROM merchants WHERE merchant_id = ?", (merchant_id,)).fetchone()
    if mrc_row is None:
        return False, f"Unknown merchant_id: {merchant_id}"

    if float(mrc_row["risk_score"]) > MAX_MERCHANT_RISK_SCORE:
        return False, f"Merchant risk_score {mrc_row['risk_score']} exceeds 0.70 threshold"
    if mrc_row["payout_status"] == "HELD_COMPLIANCE":
        return False, "Merchant payout_status is HELD_COMPLIANCE"
    if amount_usd > float(mrc_row["hold_balance_usd"]) + 1e-9:
        return False, "Payout amount exceeds merchant hold_balance_usd"

    return True, "OK"
