# Notifications
Sends push, SMS and email alerts.

- language: Go
- customer_facing: no
- owned_by -> [[teams/platform]]
- depends_on -> [[datastores/events-bus]]
- depends_on -> [[services/email-sender]]
- depends_on -> [[services/sms-gateway]]

- depends_on <- [[services/driver-app-backend]]
- affected <- [[incidents/inc-2024-027]]
- affected <- [[incidents/inc-2025-006]]
