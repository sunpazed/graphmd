# ETA predictor
Model that predicts delivery arrival times.

- aka = ETA model
- aka = eta
- language: Python
- customer_facing: no
- owned_by -> [[teams/data]] (2024-07-01/..)
- ~~owned_by -> [[teams/routing]]~~ (2021-04-01/2024-06-30)
- depends_on -> [[services/feature-store]]

- depends_on <- [[services/route-planner]]
- changes <- [[projects/eta-v2]]
- affected <- [[incidents/inc-2024-040]]
- applies_to <- [[decisions/adr-012]]
