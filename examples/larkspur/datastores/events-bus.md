# Event bus
Kafka cluster that carries events between services.

- aka = Kafka
- aka = the bus
- engine: Kafka 3.7
- owned_by -> [[teams/platform]]

- depends_on <- [[services/ledger-service]]
- depends_on <- [[services/tracking-service]]
- depends_on <- [[services/notifications]]
- depends_on <- [[services/warehouse-loader]]
- changes <- [[projects/kafka-upgrade]]
- affected <- [[incidents/inc-2024-027]]
- applies_to <- [[decisions/adr-009]]
