# Admin console
Internal tool for support staff.

- language: TypeScript
- customer_facing: no
- owned_by -> [[teams/customer-tools]]
- depends_on -> [[services/api-gateway]]
- depends_on -> [[services/auth-service]]

- changes <- [[projects/sso-rollout]]
- affected <- [[incidents/inc-2025-019]]
- applies_to <- [[decisions/adr-018]]
