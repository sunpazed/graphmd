# Main database
Postgres cluster for core shipment and user data.

- aka: PG-main, the main database
- engine: Postgres 15
- owned_by -> [[teams/platform]]

- depends_on <- [[services/auth-service]]
- depends_on <- [[services/route-planner]]
- depends_on <- [[services/tracking-service]]
- ~~depends_on <- [[services/ledger-service]]~~ (until 2023-06-30)
- ~~depends_on <- [[services/legacy-invoicer]]~~ (until 2024-03-31)
- applies_to <- [[decisions/adr-003]]
