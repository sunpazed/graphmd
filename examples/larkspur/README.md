# Larkspur memory

What our assistant knows about Larkspur Freight's engineering work: people, teams, services, data stores, vendors, customers, projects, incidents and decisions.

## How to read this store

- Each entity has one file. The folder is its type. The path without `.md` is its key: `people/ada-park.md` has the key `people/ada-park`.
- `[[people/ada-park]]` is a link to that file.
- To find an entity, make its key from its name and type (rule 5 below) and open the file. Use the index only when that file does not exist, or when you only have an alternative name for the entity.
- Each line that starts with `- `, above a file's first `## ` heading, is one fact:
  - `- role: designer` is a property. A property such as `- source: ../docs/plan.md` names a file outside the store; the path starts from this store's folder.
  - `- aka = Ada` is an alternative name for the entity. The word before `=` is optional: `- = Ada`.
  - `- member_of -> [[teams/design]]` is a relationship from this entity to another entity.
  - `- member_of <- [[people/ada-park]]` is a relationship from another entity to this entity. In `teams/design.md` it means "Ada Park is a member of the design team".
  - `- works_with <-> [[people/inês-silva]]` is a relationship that reads the same both ways.
  - `- [[teams/design.member_of]]` means more of this entity's facts are in that file. Read them as part of this file.
- Every relationship is written in both files: with `->` in one and `<-` in the other, or with `<->` in both.
- Brackets at the end of a fact give details: when it was true, and anything else about it, like `(2023-06-01/.., role: lead)`. Dates are optional. `(2023-06-01/2024-09-30)` means true from the first day to the last, both included. `(2023-06-01/..)` means true from that day on, with no end planned. An empty side means a day that is not known: `(2023-06-01/)` means it ends, or ended, on a day that is not known. A single date, like `(2026-11-03)`, means it happened on that day.
- A fact that is not struck out is true now, or from its start date if that is in the future. A struck-out fact, `~~like this~~`, is no longer true. If its brackets hold `!`, it was never true, and the text after `!` says why.
- Text below a file's first `## ` heading is free text.

## How to change this store

1. Write one fact per line. Never delete a fact.
2. To add a relationship, add the `->` line to the file of the entity it starts from, and the matching `<-` line to the other file. The two lines are the same except for the arrow and the link. If the relationship reads the same both ways, add a `<->` line to both files.
3. When a fact stops being true, strike it out and add its last day, like `(2023-06-01/2024-09-30)`, in both files. Then add the new fact.
4. If a fact was never true, strike it out and add `! <reason>` at the end of its brackets, in both files: `(2024-01-01/.. ! recorded by mistake)`, or `(! recorded by mistake)` if it has no dates.
5. To add an entity, create its file with a `# Name` line and a one-line summary, and add a line for it to the index. Its file name is its name in lower case, with `-` in place of spaces, `_`, dots and the characters `/ \ : * ? " < > |`, and without other punctuation. Keep accents and letters of other scripts: Ada Park is `people/ada-park.md` and Inês Silva is `people/inês-silva.md`.
6. Before using a new type or relationship name, add it below. Dates are YYYY-MM-DD. When the day or month is not known, write YYYY-MM or YYYY.


## Types

- `people/`: someone who works at Larkspur. Properties: `role`, `location`, `started`.
- `teams/`: a team inside Larkspur. Properties: `slack`.
- `services/`: a running software service. Properties: `language`, `customer_facing` (no or yes), `status` (retired).
- `datastores/`: a database, cache, queue or bucket. Properties: `engine`.
- `vendors/`: an outside company whose product we use. Properties: `provides`.
- `customers/`: a business that ships with us. Properties: `tier` (bronze or gold or silver), `customer_since`.
- `projects/`: a piece of planned work. Properties: `status` (active or done), `started`, `finished`.
- `incidents/`: an outage or bug that hurt customers or staff. Properties: `date`, `severity` (sev1 or sev2 or sev3).
- `decisions/`: an architecture decision record (ADR). Properties: `date`, `status` (accepted or superseded).

## Relationships

- `member_of` `people/` -> `teams/`: belongs to the team.
- `leads` `people/` -> `teams/` `projects/`: is the manager of the team, or the lead of the project.
- `reports_to` `people/` -> `people/`: has this person as their manager.
- `owned_by` `services/` `datastores/` -> `teams/`: the team responsible for running it.
- `depends_on` `services/` -> `services/` `datastores/` `vendors/`: calls it or needs it to work.
- `managed_by` `customers/` -> `people/`: their account manager.
- `uses` `customers/` -> `services/`: the customer uses this service.
- `works_on` `people/` -> `projects/`: is working or worked on the project.
- `changes` `projects/` -> `services/` `datastores/`: the project changes this system.
- `affected` `incidents/` -> `services/` `datastores/`: the incident broke or slowed this system.
- `caused_by` `incidents/` -> `services/` `datastores/` `vendors/` `projects/`: the root cause.
- `commanded_by` `incidents/` -> `people/`: the incident commander who led the response.
- `responded_to` `people/` -> `incidents/`: helped fix the incident.
- `decided_by` `decisions/` -> `people/`: made the decision.
- `applies_to` `decisions/` -> `services/` `datastores/` `teams/`: the decision is about this.
- `supersedes` `decisions/` -> `decisions/`: replaces the older decision.

## Index

One line per entity, under a heading for its type: link, name, alternative names after `=`, and summary.

### people

- [[people/alice-chen]] Alice Chen = Ally = @achen: Staff engineer.
- [[people/arjun-mehta]] Arjun Mehta: Data engineer.
- [[people/ben-okafor]] Ben Okafor = Benny: Senior engineer.
- [[people/chloe-ng]] Chloe Ng: Software engineer.
- [[people/daniel-kim]] Daniel Kim: Software engineer.
- [[people/deepa-raman]] Deepa Raman = Dee: Engineering manager.
- [[people/emma-johansson]] Emma Johansson: Software engineer.
- [[people/fatima-zahra]] Fatima Zahra = FZ: Site reliability engineer.
- [[people/grace-liu]] Grace Liu: Engineering manager.
- [[people/hannah-brooks]] Hannah Brooks: Account manager.
- [[people/hiro-tanaka]] Hiro Tanaka: Senior engineer.
- [[people/ingrid-solberg]] Ingrid Solberg: Engineering manager.
- [[people/jonas-weber]] Jonas Weber: Software engineer.
- [[people/kwame-asante]] Kwame Asante: Engineering manager.
- [[people/leo-martin]] Leo Martin: Software engineer.
- [[people/lucía-romero]] Lucía Romero = Lu = Lucia: Software engineer.
- [[people/marta-kowalski]] Marta Kowalski = Marta K: Chief technology officer.
- [[people/mei-lin]] Mei Lin: Software engineer.
- [[people/nadia-haddad]] Nadia Haddad: Senior engineer.
- [[people/owen-price]] Owen Price: Software engineer.
- [[people/paulo-mendes]] Paulo Mendes: Account manager.
- [[people/priya-natarajan]] Priya Natarajan = PN: Senior engineer.
- [[people/rafael-duarte]] Rafael Duarte = Rafa: Engineering manager.
- [[people/ruth-abara]] Ruth Abara: Chief executive.
- [[people/sam-patel]] Sam Patel = Sammy = @spatel: Senior engineer.
- [[people/sofia-rossi]] Sofia Rossi = Sof: Data scientist.
- [[people/tomás-herrera]] Tomás Herrera = Tom H = Tomas: Engineering manager.
- [[people/victor-almeida]] Victor Almeida: Head of customer success.
- [[people/yuki-sato]] Yuki Sato: Account manager.

### teams

- [[teams/customer-success]] Customer Success team = CS: Account managers for our business customers.
- [[teams/customer-tools]] Customer Tools team = ctools: The customer portal and internal admin tools.
- [[teams/data]] Data team = data eng: Data warehouse, feature store and the ETA model.
- [[teams/mobile]] Mobile team = apps team: The driver app and its backend.
- [[teams/payments]] Payments team = pay team: Billing, invoicing and the ledger.
- [[teams/platform]] Platform team = infra = platform eng: Runs shared infrastructure: the gateway, auth, messaging and databases.
- [[teams/routing]] Routing team = routes: Route planning, arrival times and shipment tracking.

### services

- [[services/admin-console]] Admin console: Internal tool for support staff.
- [[services/api-gateway]] API gateway = the gateway = gw: Front door for all public and partner API traffic.
- [[services/auth-service]] Auth service = auth: Logins, tokens and permissions.
- [[services/billing-api]] Billing API = billing: Creates charges and refunds for customers.
- [[services/customer-portal]] Customer portal = the portal: Web app where customers track shipments and pay invoices.
- [[services/driver-app-backend]] Driver app backend = DAB: API used by the driver mobile app.
- [[services/email-sender]] Email sender: Sends transactional email.
- [[services/eta-predictor]] ETA predictor = ETA model = eta: Model that predicts delivery arrival times.
- [[services/feature-store]] Feature store: Serves model features to the ETA predictor.
- [[services/invoice-worker]] Invoice worker: Builds monthly invoices and emails them.
- [[services/ledger-service]] Ledger service = ledger: Double-entry record of every money movement.
- [[services/legacy-invoicer]] Legacy invoicer: Old invoicing system. Retired.
- [[services/notifications]] Notifications: Sends push, SMS and email alerts.
- [[services/route-planner]] Route planner: Plans delivery routes for drivers.
- [[services/sms-gateway]] SMS gateway: Sends text messages to drivers and customers.
- [[services/tracking-service]] Tracking service = tracking: Live shipment tracking for customers.
- [[services/warehouse-loader]] Warehouse loader: Copies events into the data warehouse.

### datastores

- [[datastores/docs-bucket]] Documents bucket: Object storage for invoices and shipping labels.
- [[datastores/events-bus]] Event bus = Kafka = the bus: Kafka cluster that carries events between services.
- [[datastores/ledger-db]] Ledger database = PG-ledger: Postgres cluster used only by the ledger.
- [[datastores/main-db]] Main database = PG-main = the main database: Postgres cluster for core shipment and user data.
- [[datastores/redis-cache]] Redis cache: Shared cache and session store.
- [[datastores/warehouse]] Data warehouse = DW: Column store for analytics.

### vendors

- [[vendors/mailcove]] MailCove: Transactional email provider.
- [[vendors/mapwise]] Mapwise: Maps, traffic and geocoding API.
- [[vendors/payrail]] PayRail: Card payment processor.
- [[vendors/textpilot]] TextPilot: SMS delivery provider.

### customers

- [[customers/brindle-outdoor]] Brindle Outdoor: Outdoor gear retailer shipping to 40 stores.
- [[customers/halyard-marine]] Halyard Marine: Boat parts supplier.
- [[customers/juniper-health]] Juniper Health: Clinic network shipping medical supplies.
- [[customers/okapi-pharma]] Okapi Pharma: Pharmacy distributor that uses our API directly.
- [[customers/quayside-grocers]] Quayside Grocers: Regional grocery chain.
- [[customers/tern-apparel]] Tern Apparel: Online clothing brand.

### projects

- [[projects/driver-app-rewrite]] Driver app rewrite: Rebuild of the driver app backend API.
- [[projects/eta-v2]] ETA v2: Second version of the ETA model, using live traffic.
- [[projects/invoice-rewrite]] Invoice rewrite: Replace the legacy invoicer with the invoice worker.
- [[projects/kafka-upgrade]] Kafka upgrade: Upgrade of the event bus to Kafka 3.7.
- [[projects/ledger-migration]] Ledger migration: Move all ledger history to the ledger database and drop the old tables.
- [[projects/sso-rollout]] SSO rollout: Single sign-on for the portal and internal tools.

### incidents

- [[incidents/inc-2024-011]] INC-2024-011: Invoices emailed twice to 300 customers.
- [[incidents/inc-2024-027]] INC-2024-027: Event delivery stalled during the Kafka upgrade.
- [[incidents/inc-2024-040]] INC-2024-040: ETA predictions late by about 20 minutes.
- [[incidents/inc-2025-006]] INC-2025-006: Driver SMS alerts delayed by up to an hour.
- [[incidents/inc-2025-019]] INC-2025-019: Logins failing in the customer portal and admin console.
- [[incidents/inc-2025-033]] INC-2025-033: Duplicate ledger entries for refunds.
- [[incidents/inc-2026-004]] INC-2026-004: Map tiles missing on the tracking page.
- [[incidents/inc-2026-021]] INC-2026-021: Card payments failing at checkout.

### decisions

- [[decisions/adr-003]] ADR-003: Keep ledger tables in the main database.
- [[decisions/adr-007]] ADR-007: Move the ledger to its own Postgres cluster.
- [[decisions/adr-009]] ADR-009: Use Kafka as the event bus for all services.
- [[decisions/adr-012]] ADR-012: Move the ETA model to the Data team.
- [[decisions/adr-015]] ADR-015: Retire the legacy invoicer.
- [[decisions/adr-018]] ADR-018: Single sign-on for all internal tools.
