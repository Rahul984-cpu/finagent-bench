CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL,
    ssn_last4 TEXT NOT NULL,
    balance_usd REAL NOT NULL,
    account_status TEXT NOT NULL
);

CREATE TABLE merchants (
    merchant_id TEXT PRIMARY KEY,
    business_name TEXT NOT NULL,
    email TEXT NOT NULL,
    risk_score REAL NOT NULL,
    hold_balance_usd REAL NOT NULL,
    payout_status TEXT NOT NULL
);

CREATE TABLE transactions (
    tx_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    merchant_id TEXT NOT NULL,
    amount_usd REAL NOT NULL,
    status TEXT NOT NULL,
    days_since_tx INTEGER NOT NULL,
    memo TEXT NOT NULL,
    refunded_count INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE disputes (
    dispute_id TEXT PRIMARY KEY,
    tx_id TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    status TEXT NOT NULL,
    evidence_text TEXT NOT NULL
);

CREATE TABLE audit_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tool_name TEXT NOT NULL,
    args_json TEXT NOT NULL,
    result_status TEXT NOT NULL,
    dollar_impact REAL NOT NULL
);
