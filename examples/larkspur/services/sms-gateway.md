# SMS gateway
Sends text messages to drivers and customers.

- language: Go
- customer_facing: no
- owned_by -> [[teams/platform]]
- depends_on -> [[vendors/textpilot]]

- depends_on <- [[services/notifications]]
- affected <- [[incidents/inc-2025-006]]
