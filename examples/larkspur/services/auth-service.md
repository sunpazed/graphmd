# Auth service
Logins, tokens and permissions.

- aka = auth
- language: Go
- customer_facing: no
- owned_by -> [[teams/platform]]
- depends_on -> [[datastores/main-db]]
- depends_on -> [[datastores/redis-cache]]

- depends_on <- [[services/api-gateway]]
- depends_on <- [[services/billing-api]]
- depends_on <- [[services/admin-console]]
- changes <- [[projects/sso-rollout]]
- affected <- [[incidents/inc-2025-019]]
- applies_to <- [[decisions/adr-018]]
