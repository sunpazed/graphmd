# Ledger service
Double-entry record of every money movement.

- aka: ledger
- language: Kotlin
- customer_facing: no
- owned_by -> [[teams/payments]]
- depends_on -> [[datastores/events-bus]]
- depends_on -> [[datastores/ledger-db]] (from 2023-07-01)
- ~~depends_on -> [[datastores/main-db]]~~ (until 2023-06-30)

- depends_on <- [[services/billing-api]]
- depends_on <- [[services/invoice-worker]]
- changes <- [[projects/ledger-migration]]
- affected <- [[incidents/inc-2025-033]]
- applies_to <- [[decisions/adr-003]]
- applies_to <- [[decisions/adr-007]]
