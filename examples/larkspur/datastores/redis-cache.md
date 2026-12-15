# Redis cache
Shared cache and session store.

- engine: Redis 7
- owned_by -> [[teams/platform]]

- depends_on <- [[services/api-gateway]]
- depends_on <- [[services/auth-service]]
- depends_on <- [[services/feature-store]]
- caused_by <- [[incidents/inc-2025-019]]
