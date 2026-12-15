# Customer portal
Web app where customers track shipments and pay invoices.

- aka: the portal
- language: TypeScript
- customer_facing: yes
- owned_by -> [[teams/customer-tools]] (from 2022-05-01)
- ~~owned_by -> [[teams/routing]]~~ (from 2020-10-01, until 2022-04-30)
- depends_on -> [[services/api-gateway]]
- depends_on -> [[services/billing-api]]
- depends_on -> [[services/tracking-service]]

- uses <- [[customers/brindle-outdoor]]
- uses <- [[customers/quayside-grocers]]
- uses <- [[customers/tern-apparel]]
- uses <- [[customers/juniper-health]]
- changes <- [[projects/sso-rollout]]
- affected <- [[incidents/inc-2025-019]]
