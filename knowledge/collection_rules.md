# Collection dashboard — approved business rules
Document ID: COL-001 | Version: 1 | Owner: Finance | Status: approved
Source: synthetic assignment sandbox.

The net collection total for a team and business date is the sum of settled ledger amounts. Pending and failed transactions must not count. Settled refunds are negative amounts and must reduce the total. Do not aggregate unrelated dates or teams. Amounts are stored as integer paise (100 paise = INR 1). The dashboard must return zero for an empty period.
