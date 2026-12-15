# Email sender
Sends transactional email.

- language: Go
- customer_facing: no
- owned_by -> [[teams/platform]]
- depends_on -> [[vendors/mailcove]]

- depends_on <- [[services/invoice-worker]]
- depends_on <- [[services/notifications]]
- ~~depends_on <- [[services/legacy-invoicer]]~~ (until 2024-03-31)
