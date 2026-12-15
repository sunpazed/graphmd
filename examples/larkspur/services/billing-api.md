# Billing API
Creates charges and refunds for customers.

- aka = billing
- language: Kotlin
- customer_facing: yes
- owned_by -> [[teams/payments]]
- depends_on -> [[services/auth-service]]
- depends_on -> [[services/ledger-service]]
- depends_on -> [[vendors/payrail]]

- depends_on <- [[services/customer-portal]]
- uses <- [[customers/brindle-outdoor]]
- uses <- [[customers/halyard-marine]]
- uses <- [[customers/juniper-health]]
- changes <- [[projects/ledger-migration]]
- affected <- [[incidents/inc-2025-033]]
- affected <- [[incidents/inc-2026-021]]

## Notes

Refunds over 10,000 EUR need manual approval from Payments.
