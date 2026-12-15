# Data warehouse
Column store for analytics.

- aka = DW
- engine: ClickHouse
- owned_by -> [[teams/data]]

- depends_on <- [[services/feature-store]]
- depends_on <- [[services/warehouse-loader]]
