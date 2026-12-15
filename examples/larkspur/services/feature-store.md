# Feature store
Serves model features to the ETA predictor.

- language: Python
- customer_facing: no
- owned_by -> [[teams/data]]
- depends_on -> [[datastores/redis-cache]]
- depends_on -> [[datastores/warehouse]]

- depends_on <- [[services/eta-predictor]]
- changes <- [[projects/eta-v2]]
- caused_by <- [[incidents/inc-2024-040]]
