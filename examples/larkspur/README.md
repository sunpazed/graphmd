# Larkspur memory

What our assistant knows about Larkspur Freight's engineering work: people, teams, services, data stores, vendors, customers, projects, incidents and decisions.

## How to read this store

- Each thing has one file. The folder is its type and the file name is its id: `people/alice-chen.md`.
- `[[people/alice-chen]]` is a link to that file. Add `.md` to get the file name.
- In a thing's file, each line that starts with `- ` is one fact about that thing.
  - `- role: staff engineer` is a property.
  - `- member_of -> [[teams/payments]]` is a relationship from this thing to another thing.
  - `- member_of <- [[people/alice-chen]]` is a relationship from another thing to this thing. In `teams/payments.md` it means "Alice Chen is a member of the Payments team".
- Every relationship is written in both files, with `->` in one and `<-` in the other. So a thing's file lists all its relationships, in both directions.
- Brackets at the end of a line give details: `(from 2023-06-01, until 2024-09-30)` are the first and last days the fact was true.
- A fact that is no longer true is struck out, like `- ~~member_of -> [[teams/routing]]~~ (from 2021-03-01, until 2023-05-31)`. Facts are never deleted.
- Text under `## Notes` is free text.

## How to change this store

1. Write one fact per line.
2. To add a relationship, add the `->` line to the file of the thing it starts from, and the matching `<-` line to the other thing's file. Both lines have the same name, brackets and strike-out; only the arrow and the link differ.
3. When a fact stops being true, strike it out and add `until` with the last day it was true, in both files. Then add the new fact.
4. If a fact was never true, strike it out and add `wrong: <reason>` in the brackets.
5. To add a thing, create its file with a `# Name` line and a one-line summary, then add it to the index below.
6. Use only the relationship names listed below. Dates are YYYY-MM-DD.

## Types

- `people/` person: someone who works at Larkspur. Properties: role, location, started.
- `teams/` team: a team inside Larkspur. Properties: slack.
- `services/` service: a running software service. Properties: language, customer_facing (no or yes), status (retired).
- `datastores/` data store: a database, cache, queue or bucket. Properties: engine.
- `vendors/` vendor: an outside company whose product we use. Properties: provides.
- `customers/` customer: a business that ships with us. Properties: tier (bronze or gold or silver), customer_since.
- `projects/` project: a piece of planned work. Properties: status (active or done), started, finished.
- `incidents/` incident: an outage or bug that hurt customers or staff. Properties: date, severity (sev1 or sev2 or sev3).
- `decisions/` decision: an architecture decision record (ADR). Properties: date, status (accepted or superseded).

## Relationships

- `member_of` person -> team: belongs to the team
- `leads` person -> team or project: is the manager of the team, or the lead of the project
- `reports_to` person -> person: has this person as their manager
- `owned_by` service or data store -> team: the team responsible for running it
- `depends_on` service -> service, data store or vendor: calls it or needs it to work
- `managed_by` customer -> person: their account manager
- `uses` customer -> service: the customer uses this service
- `works_on` person -> project: is working or worked on the project
- `changes` project -> service or data store: the project changes this system
- `affected` incident -> service or data store: the incident broke or slowed this system
- `caused_by` incident -> service, data store, vendor or project: the root cause
- `commanded_by` incident -> person: the incident commander who led the response
- `responded_to` person -> incident: helped fix the incident
- `decided_by` decision -> person: made the decision
- `applies_to` decision -> service, data store or team: the decision is about this
- `supersedes` decision -> decision: replaces the older decision

## Index

### people (29)
- [[people/ruth-abara]] Ruth Abara — Chief executive.
- [[people/marta-kowalski]] Marta Kowalski (aka Marta K) — Chief technology officer.
- [[people/victor-almeida]] Victor Almeida — Head of customer success.
- [[people/deepa-raman]] Deepa Raman (aka Dee) — Engineering manager.
- [[people/tomas-herrera]] Tomás Herrera (aka Tom H, Tomas) — Engineering manager.
- [[people/grace-liu]] Grace Liu — Engineering manager.
- [[people/kwame-asante]] Kwame Asante — Engineering manager.
- [[people/ingrid-solberg]] Ingrid Solberg — Engineering manager.
- [[people/rafael-duarte]] Rafael Duarte (aka Rafa) — Engineering manager.
- [[people/alice-chen]] Alice Chen (aka Ally, @achen) — Staff engineer.
- [[people/ben-okafor]] Ben Okafor (aka Benny) — Senior engineer.
- [[people/sam-patel]] Sam Patel (aka Sammy, @spatel) — Senior engineer.
- [[people/chloe-ng]] Chloe Ng — Software engineer.
- [[people/priya-natarajan]] Priya Natarajan (aka PN) — Senior engineer.
- [[people/jonas-weber]] Jonas Weber — Software engineer.
- [[people/lucia-romero]] Lucía Romero (aka Lu, Lucia) — Software engineer.
- [[people/hiro-tanaka]] Hiro Tanaka — Senior engineer.
- [[people/fatima-zahra]] Fatima Zahra (aka FZ) — Site reliability engineer.
- [[people/owen-price]] Owen Price — Software engineer.
- [[people/nadia-haddad]] Nadia Haddad — Senior engineer.
- [[people/leo-martin]] Leo Martin — Software engineer.
- [[people/mei-lin]] Mei Lin — Software engineer.
- [[people/arjun-mehta]] Arjun Mehta — Data engineer.
- [[people/sofia-rossi]] Sofia Rossi (aka Sof) — Data scientist.
- [[people/daniel-kim]] Daniel Kim — Software engineer.
- [[people/emma-johansson]] Emma Johansson — Software engineer.
- [[people/hannah-brooks]] Hannah Brooks — Account manager.
- [[people/paulo-mendes]] Paulo Mendes — Account manager.
- [[people/yuki-sato]] Yuki Sato — Account manager.

### teams (7)
- [[teams/platform]] Platform team (aka infra, platform eng) — Runs shared infrastructure: the gateway, auth, messaging and databases.
- [[teams/payments]] Payments team (aka pay team) — Billing, invoicing and the ledger.
- [[teams/routing]] Routing team (aka routes) — Route planning, arrival times and shipment tracking.
- [[teams/mobile]] Mobile team (aka apps team) — The driver app and its backend.
- [[teams/data]] Data team (aka data eng) — Data warehouse, feature store and the ETA model.
- [[teams/customer-tools]] Customer Tools team (aka ctools) — The customer portal and internal admin tools.
- [[teams/customer-success]] Customer Success team (aka CS) — Account managers for our business customers.

### services (17)
- [[services/api-gateway]] API gateway (aka the gateway, gw) — Front door for all public and partner API traffic.
- [[services/auth-service]] Auth service (aka auth) — Logins, tokens and permissions.
- [[services/billing-api]] Billing API (aka billing) — Creates charges and refunds for customers.
- [[services/ledger-service]] Ledger service (aka ledger) — Double-entry record of every money movement.
- [[services/invoice-worker]] Invoice worker — Builds monthly invoices and emails them.
- [[services/legacy-invoicer]] Legacy invoicer — Old invoicing system. Retired.
- [[services/route-planner]] Route planner — Plans delivery routes for drivers.
- [[services/eta-predictor]] ETA predictor (aka ETA model, eta) — Model that predicts delivery arrival times.
- [[services/tracking-service]] Tracking service (aka tracking) — Live shipment tracking for customers.
- [[services/driver-app-backend]] Driver app backend (aka DAB) — API used by the driver mobile app.
- [[services/notifications]] Notifications — Sends push, SMS and email alerts.
- [[services/email-sender]] Email sender — Sends transactional email.
- [[services/sms-gateway]] SMS gateway — Sends text messages to drivers and customers.
- [[services/customer-portal]] Customer portal (aka the portal) — Web app where customers track shipments and pay invoices.
- [[services/admin-console]] Admin console — Internal tool for support staff.
- [[services/feature-store]] Feature store — Serves model features to the ETA predictor.
- [[services/warehouse-loader]] Warehouse loader — Copies events into the data warehouse.

### datastores (6)
- [[datastores/main-db]] Main database (aka PG-main, the main database) — Postgres cluster for core shipment and user data.
- [[datastores/ledger-db]] Ledger database (aka PG-ledger) — Postgres cluster used only by the ledger.
- [[datastores/redis-cache]] Redis cache — Shared cache and session store.
- [[datastores/events-bus]] Event bus (aka Kafka, the bus) — Kafka cluster that carries events between services.
- [[datastores/warehouse]] Data warehouse (aka DW) — Column store for analytics.
- [[datastores/docs-bucket]] Documents bucket — Object storage for invoices and shipping labels.

### vendors (4)
- [[vendors/payrail]] PayRail — Card payment processor.
- [[vendors/mapwise]] Mapwise — Maps, traffic and geocoding API.
- [[vendors/textpilot]] TextPilot — SMS delivery provider.
- [[vendors/mailcove]] MailCove — Transactional email provider.

### customers (6)
- [[customers/brindle-outdoor]] Brindle Outdoor — Outdoor gear retailer shipping to 40 stores.
- [[customers/quayside-grocers]] Quayside Grocers — Regional grocery chain.
- [[customers/okapi-pharma]] Okapi Pharma — Pharmacy distributor that uses our API directly.
- [[customers/tern-apparel]] Tern Apparel — Online clothing brand.
- [[customers/halyard-marine]] Halyard Marine — Boat parts supplier.
- [[customers/juniper-health]] Juniper Health — Clinic network shipping medical supplies.

### projects (6)
- [[projects/ledger-migration]] Ledger migration — Move all ledger history to the ledger database and drop the old tables.
- [[projects/eta-v2]] ETA v2 — Second version of the ETA model, using live traffic.
- [[projects/driver-app-rewrite]] Driver app rewrite — Rebuild of the driver app backend API.
- [[projects/sso-rollout]] SSO rollout — Single sign-on for the portal and internal tools.
- [[projects/kafka-upgrade]] Kafka upgrade — Upgrade of the event bus to Kafka 3.7.
- [[projects/invoice-rewrite]] Invoice rewrite — Replace the legacy invoicer with the invoice worker.

### incidents (8)
- [[incidents/inc-2024-011]] INC-2024-011 — Invoices emailed twice to 300 customers.
- [[incidents/inc-2024-027]] INC-2024-027 — Event delivery stalled during the Kafka upgrade.
- [[incidents/inc-2024-040]] INC-2024-040 — ETA predictions late by about 20 minutes.
- [[incidents/inc-2025-006]] INC-2025-006 — Driver SMS alerts delayed by up to an hour.
- [[incidents/inc-2025-019]] INC-2025-019 — Logins failing in the customer portal and admin console.
- [[incidents/inc-2025-033]] INC-2025-033 — Duplicate ledger entries for refunds.
- [[incidents/inc-2026-004]] INC-2026-004 — Map tiles missing on the tracking page.
- [[incidents/inc-2026-021]] INC-2026-021 — Card payments failing at checkout.

### decisions (6)
- [[decisions/adr-003]] ADR-003 — Keep ledger tables in the main database.
- [[decisions/adr-007]] ADR-007 — Move the ledger to its own Postgres cluster.
- [[decisions/adr-009]] ADR-009 — Use Kafka as the event bus for all services.
- [[decisions/adr-012]] ADR-012 — Move the ETA model to the Data team.
- [[decisions/adr-015]] ADR-015 — Retire the legacy invoicer.
- [[decisions/adr-018]] ADR-018 — Single sign-on for all internal tools.
