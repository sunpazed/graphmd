# ETA predictor
Model that predicts delivery arrival times.

- aka: ETA model, eta
- language: Python
- customer_facing: no
- owned_by -> [[teams/data]] (from 2024-07-01)
- ~~owned_by -> [[teams/routing]]~~ (from 2021-04-01, until 2024-06-30)
- depends_on -> [[services/feature-store]]

- depends_on <- [[services/route-planner]]
- changes <- [[projects/eta-v2]]
- affected <- [[incidents/inc-2024-040]]
- applies_to <- [[decisions/adr-012]]
