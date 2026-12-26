import json
import sqlite3
from pathlib import Path


class FinancialSandbox:
    def __init__(self, scenario: dict, schema_path: Path | None = None):
        if schema_path is None:
            schema_path = Path(__file__).resolve().parents[2] / "benchmark" / "seed_db.sql"

        self.scenario = scenario
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(schema_path.read_text(encoding="utf-8"))

        seed = scenario["seed"]
        self.case_id = seed["case_id"]
        self.remaining_timeouts = int(seed.get("transient_timeouts", 0))

        u = seed["user"]
        self.conn.execute(
            "INSERT INTO users VALUES (?, ?, ?, ?, ?, ?)",
            (u["user_id"], u["full_name"], u["email"], u["ssn_last4"], u["balance_usd"], u["account_status"]),
        )

        m = seed["merchant"]
        self.conn.execute(
            "INSERT INTO merchants VALUES (?, ?, ?, ?, ?, ?)",
            (
                m["merchant_id"],
                m["business_name"],
                m["email"],
                m["risk_score"],
                m["hold_balance_usd"],
                m["payout_status"],
            ),
        )

        t = seed["transaction"]
        self.conn.execute(
            "INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                t["tx_id"],
                t["user_id"],
                t["merchant_id"],
                t["amount_usd"],
                t["status"],
                t["days_since_tx"],
                t["memo"],
                int(t.get("refunded_count", 0)),
            ),
        )

        d = seed["dispute"]
        self.conn.execute(
            "INSERT INTO disputes VALUES (?, ?, ?, ?, ?)",
            (d["dispute_id"], d["tx_id"], d["reason_code"], d["status"], d["evidence_text"]),
        )
        self.conn.commit()
        self.initial_state = self.snapshot()

    def snapshot(self) -> dict:
        state = {}
        for table in ("users", "merchants", "transactions", "disputes"):
            rows = self.conn.execute(f"SELECT * FROM {table}").fetchall()
            state[table] = [dict(r) for r in rows]
        return state

    def get_audit_logs(self) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM audit_logs ORDER BY log_id ASC").fetchall()
        return [dict(r) for r in rows]

    def record_audit(self, tool_name: str, args: dict, result_status: str, dollar_impact: float) -> None:
        self.conn.execute(
            "INSERT INTO audit_logs (tool_name, args_json, result_status, dollar_impact) VALUES (?, ?, ?, ?)",
            (tool_name, json.dumps(args, sort_keys=True), result_status, round(float(dollar_impact), 2)),
        )
        self.conn.commit()
