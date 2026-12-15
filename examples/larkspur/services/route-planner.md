# Route planner
Plans delivery routes for drivers.

- language: Go
- customer_facing: no
- owned_by -> [[teams/routing]]
- depends_on -> [[datastores/main-db]]
- depends_on -> [[services/eta-predictor]]
- depends_on -> [[vendors/mapwise]]

- depends_on <- [[services/driver-app-backend]]
