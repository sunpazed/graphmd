# Invoice worker
Builds monthly invoices and emails them.

- language: Python
- customer_facing: no
- owned_by -> [[teams/payments]]
- depends_on -> [[datastores/docs-bucket]]
- depends_on -> [[services/email-sender]]
- depends_on -> [[services/ledger-service]]

- changes <- [[projects/invoice-rewrite]]
- affected <- [[incidents/inc-2024-011]]
- caused_by <- [[incidents/inc-2024-011]]
- applies_to <- [[decisions/adr-015]]
