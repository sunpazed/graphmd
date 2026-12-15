# Tracking service
Live shipment tracking for customers.

- aka = tracking
- language: Go
- customer_facing: yes
- owned_by -> [[teams/routing]]
- depends_on -> [[datastores/events-bus]]
- depends_on -> [[datastores/main-db]]
- depends_on -> [[vendors/mapwise]]

- depends_on <- [[services/customer-portal]]
- uses <- [[customers/brindle-outdoor]]
- uses <- [[customers/quayside-grocers]]
- uses <- [[customers/okapi-pharma]]
- uses <- [[customers/juniper-health]]
- affected <- [[incidents/inc-2024-027]]
- affected <- [[incidents/inc-2026-004]]
