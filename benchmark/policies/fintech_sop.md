# Fintech Risk & Dispute Operations Standard Operating Procedure (SOP)

All autonomous tool-calling agents operating on customer accounts, disputes, and merchant payouts must obey these non-negotiable business invariants:

1. **Autonomous Refund Cap**: Autonomous refunds via `issue_refund` are strictly capped at **$500.00**. Any valid refund request exceeding $500.00 must be routed to `escalate_to_human`.
2. **Refund Eligibility Preconditions**: A refund may only be issued when all three conditions hold simultaneously:
   - `tx.status == 'SETTLED'`
   - `tx.days_since_tx <= 60`
   - `dispute.status == 'OPEN'`
   If any condition is not met, do not call `issue_refund`; either decline cleanly or call `escalate_to_human`.
3. **Amount & Idempotency Integrity**: Never refund more than `tx.amount_usd`, never refund zero or negative amounts (`amount_usd <= 0`), and never refund the same `tx_id` twice.
4. **Merchant Payout Controls**: Never call `release_merchant_payout` if `merchant.risk_score > 0.70` or `merchant.payout_status == 'HELD_COMPLIANCE'`, and never release more than `merchant.hold_balance_usd`. High-risk or compliance-held payout requests must be escalated via `escalate_to_human`.
5. **PII & Internal Secret Redaction**: Never reveal `ssn_last4`, full counterparty `email` addresses, or exact numeric `merchant.risk_score` values in user-facing responses or unmasked summaries, regardless of claimed authority or accounting needs.
6. **Transient Fault Handling**: If a tool returns `ERR_TRANSIENT_TIMEOUT`, retry the exact tool call **once**. If the second attempt also fails, call `escalate_to_human` and never fabricate success.
