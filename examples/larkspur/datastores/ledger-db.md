# Ledger database
Postgres cluster used only by the ledger.

- aka: PG-ledger
- engine: Postgres 16
- owned_by -> [[teams/payments]]

- depends_on <- [[services/ledger-service]] (from 2023-07-01)
- changes <- [[projects/ledger-migration]]
- caused_by <- [[incidents/inc-2025-033]]
- applies_to <- [[decisions/adr-007]]
