"""The test world: Larkspur Freight, a fictional logistics company.

This is the single source of truth for the tests. tests/build.py renders it
into each storage format, so every format holds exactly the same facts.

Dates: `from` is the first day a fact was true, `until` the last day.
"""

TODAY = "2026-12-15"

# folder -> (type name, description)
TYPES = {
    "people": ("person", "someone who works at Larkspur"),
    "teams": ("team", "a team inside Larkspur"),
    "services": ("service", "a running software service"),
    "datastores": ("data store", "a database, cache, queue or bucket"),
    "vendors": ("vendor", "an outside company whose product we use"),
    "customers": ("customer", "a business that ships with us"),
    "projects": ("project", "a piece of planned work"),
    "incidents": ("incident", "an outage or bug that hurt customers or staff"),
    "decisions": ("decision", "an architecture decision record (ADR)"),
}

# name -> (from types, to types, meaning)
RELS = {
    "member_of": ("person", "team", "belongs to the team"),
    "leads": ("person", "team or project", "is the manager of the team, or the lead of the project"),
    "reports_to": ("person", "person", "has this person as their manager"),
    "owned_by": ("service or data store", "team", "the team responsible for running it"),
    "depends_on": ("service", "service, data store or vendor", "calls it or needs it to work"),
    "managed_by": ("customer", "person", "their account manager"),
    "uses": ("customer", "service", "the customer uses this service"),
    "works_on": ("person", "project", "is working or worked on the project"),
    "changes": ("project", "service or data store", "the project changes this system"),
    "affected": ("incident", "service or data store", "the incident broke or slowed this system"),
    "caused_by": ("incident", "service, data store, vendor or project", "the root cause"),
    "commanded_by": ("incident", "person", "the incident commander who led the response"),
    "responded_to": ("person", "incident", "helped fix the incident"),
    "decided_by": ("decision", "person", "made the decision"),
    "applies_to": ("decision", "service, data store or team", "the decision is about this"),
    "supersedes": ("decision", "decision", "replaces the older decision"),
}

# id -> dict(title, summary, aka=[...], props=[(key, value, details)], notes="...")
N = {}


def node(node_id, title, summary, aka=(), props=(), notes=""):
    N[node_id] = dict(title=title, summary=summary, aka=list(aka), props=list(props), notes=notes)


# ---------------------------------------------------------------- people
P = "people/"
node(P + "ruth-abara", "Ruth Abara", "Chief executive.", props=[("role", "chief executive"), ("location", "Lagos")])
node(P + "marta-kowalski", "Marta Kowalski", "Chief technology officer.", aka=["Marta K"],
     props=[("role", "chief technology officer"), ("location", "Warsaw")])
node(P + "victor-almeida", "Victor Almeida", "Head of customer success.",
     props=[("role", "head of customer success"), ("location", "Porto")])
node(P + "deepa-raman", "Deepa Raman", "Engineering manager.", aka=["Dee"],
     props=[("role", "engineering manager"), ("location", "Lisbon")],
     notes="Runs the payments weekly on Tuesdays at 10:00 Lisbon time.")
node(P + "tomas-herrera", "Tomás Herrera", "Engineering manager.", aka=["Tom H", "Tomas"],
     props=[("role", "engineering manager"), ("location", "Madrid")])
node(P + "grace-liu", "Grace Liu", "Engineering manager.", props=[("role", "engineering manager"), ("location", "Toronto")])
node(P + "kwame-asante", "Kwame Asante", "Engineering manager.", props=[("role", "engineering manager"), ("location", "Accra")])
node(P + "ingrid-solberg", "Ingrid Solberg", "Engineering manager.", props=[("role", "engineering manager"), ("location", "Oslo")])
node(P + "rafael-duarte", "Rafael Duarte", "Engineering manager.", aka=["Rafa"],
     props=[("role", "engineering manager"), ("location", "São Paulo")])
node(P + "alice-chen", "Alice Chen", "Staff engineer.", aka=["Ally", "@achen"],
     props=[("role", "staff engineer"), ("location", "Lisbon"), ("started", "2021-03-01")],
     notes="Prefers written design docs to meetings. Main contact for anything about how money moves through our systems.")
node(P + "ben-okafor", "Ben Okafor", "Senior engineer.", aka=["Benny"],
     props=[("role", "senior engineer"), ("location", "Lagos")])
node(P + "sam-patel", "Sam Patel", "Senior engineer.", aka=["Sammy", "@spatel"],
     props=[("role", "senior engineer"), ("location", "London")],
     notes="Moved to Platform to work on single sign-on. Still the person who knows the old billing code best.")
node(P + "chloe-ng", "Chloe Ng", "Software engineer.", props=[("role", "software engineer"), ("location", "Singapore")])
node(P + "priya-natarajan", "Priya Natarajan", "Senior engineer.", aka=["PN"],
     props=[("role", "senior engineer"), ("location", "Bangalore")])
node(P + "jonas-weber", "Jonas Weber", "Software engineer.", props=[("role", "software engineer"), ("location", "Berlin")])
node(P + "lucia-romero", "Lucía Romero", "Software engineer.", aka=["Lu", "Lucia"],
     props=[("role", "software engineer"), ("location", "Buenos Aires")])
node(P + "hiro-tanaka", "Hiro Tanaka", "Senior engineer.", props=[("role", "senior engineer"), ("location", "Tokyo")],
     notes="On-call lead for auth.")
node(P + "fatima-zahra", "Fatima Zahra", "Site reliability engineer.", aka=["FZ"],
     props=[("role", "site reliability engineer"), ("location", "Casablanca")])
node(P + "owen-price", "Owen Price", "Software engineer.", props=[("role", "software engineer"), ("location", "Cardiff")])
node(P + "nadia-haddad", "Nadia Haddad", "Senior engineer.", props=[("role", "senior engineer"), ("location", "Beirut")])
node(P + "leo-martin", "Leo Martin", "Software engineer.", props=[("role", "software engineer"), ("location", "Lyon")])
node(P + "mei-lin", "Mei Lin", "Software engineer.", props=[("role", "software engineer"), ("location", "Taipei")])
node(P + "arjun-mehta", "Arjun Mehta", "Data engineer.", props=[("role", "data engineer"), ("location", "Pune")])
node(P + "sofia-rossi", "Sofia Rossi", "Data scientist.", aka=["Sof"], props=[("role", "data scientist"), ("location", "Milan")])
node(P + "daniel-kim", "Daniel Kim", "Software engineer.", props=[("role", "software engineer"), ("location", "Seoul")])
node(P + "emma-johansson", "Emma Johansson", "Software engineer.", props=[("role", "software engineer"), ("location", "Stockholm")])
node(P + "hannah-brooks", "Hannah Brooks", "Account manager.", props=[("role", "account manager"), ("location", "Dublin")])
node(P + "paulo-mendes", "Paulo Mendes", "Account manager.", props=[("role", "account manager"), ("location", "Lisbon")])
node(P + "yuki-sato", "Yuki Sato", "Account manager.", props=[("role", "account manager"), ("location", "Osaka")])

# ---------------------------------------------------------------- teams
T = "teams/"
node(T + "platform", "Platform team", "Runs shared infrastructure: the gateway, auth, messaging and databases.",
     aka=["infra", "platform eng"], props=[("slack", "#team-platform")])
node(T + "payments", "Payments team", "Billing, invoicing and the ledger.", aka=["pay team"], props=[("slack", "#team-payments")])
node(T + "routing", "Routing team", "Route planning, arrival times and shipment tracking.", aka=["routes"],
     props=[("slack", "#team-routing")])
node(T + "mobile", "Mobile team", "The driver app and its backend.", aka=["apps team"], props=[("slack", "#team-mobile")])
node(T + "data", "Data team", "Data warehouse, feature store and the ETA model.", aka=["data eng"], props=[("slack", "#team-data")])
node(T + "customer-tools", "Customer Tools team", "The customer portal and internal admin tools.", aka=["ctools"],
     props=[("slack", "#team-ctools")])
node(T + "customer-success", "Customer Success team", "Account managers for our business customers.", aka=["CS"],
     props=[("slack", "#cs")])

# ---------------------------------------------------------------- services
S = "services/"
node(S + "api-gateway", "API gateway", "Front door for all public and partner API traffic.", aka=["the gateway", "gw"],
     props=[("language", "Go"), ("customer_facing", "yes")],
     notes="Rate limit is 600 requests per minute per API key. Its config lives in the platform-config repo.")
node(S + "auth-service", "Auth service", "Logins, tokens and permissions.", aka=["auth"],
     props=[("language", "Go"), ("customer_facing", "no")])
node(S + "billing-api", "Billing API", "Creates charges and refunds for customers.", aka=["billing"],
     props=[("language", "Kotlin"), ("customer_facing", "yes")],
     notes="Refunds over 10,000 EUR need manual approval from Payments.")
node(S + "ledger-service", "Ledger service", "Double-entry record of every money movement.", aka=["ledger"],
     props=[("language", "Kotlin"), ("customer_facing", "no")])
node(S + "invoice-worker", "Invoice worker", "Builds monthly invoices and emails them.",
     props=[("language", "Python"), ("customer_facing", "no")])
node(S + "legacy-invoicer", "Legacy invoicer", "Old invoicing system. Retired.",
     props=[("language", "PHP"), ("customer_facing", "no"), ("status", "retired", {"from": "2024-04-01"})])
node(S + "route-planner", "Route planner", "Plans delivery routes for drivers.",
     props=[("language", "Go"), ("customer_facing", "no")])
node(S + "eta-predictor", "ETA predictor", "Model that predicts delivery arrival times.", aka=["ETA model", "eta"],
     props=[("language", "Python"), ("customer_facing", "no")])
node(S + "tracking-service", "Tracking service", "Live shipment tracking for customers.", aka=["tracking"],
     props=[("language", "Go"), ("customer_facing", "yes")])
node(S + "driver-app-backend", "Driver app backend", "API used by the driver mobile app.", aka=["DAB"],
     props=[("language", "Kotlin"), ("customer_facing", "no")])
node(S + "notifications", "Notifications", "Sends push, SMS and email alerts.",
     props=[("language", "Go"), ("customer_facing", "no")])
node(S + "email-sender", "Email sender", "Sends transactional email.", props=[("language", "Go"), ("customer_facing", "no")])
node(S + "sms-gateway", "SMS gateway", "Sends text messages to drivers and customers.",
     props=[("language", "Go"), ("customer_facing", "no")])
node(S + "customer-portal", "Customer portal", "Web app where customers track shipments and pay invoices.", aka=["the portal"],
     props=[("language", "TypeScript"), ("customer_facing", "yes")])
node(S + "admin-console", "Admin console", "Internal tool for support staff.",
     props=[("language", "TypeScript"), ("customer_facing", "no")])
node(S + "feature-store", "Feature store", "Serves model features to the ETA predictor.",
     props=[("language", "Python"), ("customer_facing", "no")])
node(S + "warehouse-loader", "Warehouse loader", "Copies events into the data warehouse.",
     props=[("language", "Python"), ("customer_facing", "no")])

# ---------------------------------------------------------------- data stores
D = "datastores/"
node(D + "main-db", "Main database", "Postgres cluster for core shipment and user data.", aka=["PG-main", "the main database"],
     props=[("engine", "Postgres 15")])
node(D + "ledger-db", "Ledger database", "Postgres cluster used only by the ledger.", aka=["PG-ledger"],
     props=[("engine", "Postgres 16")])
node(D + "redis-cache", "Redis cache", "Shared cache and session store.", props=[("engine", "Redis 7")])
node(D + "events-bus", "Event bus", "Kafka cluster that carries events between services.", aka=["Kafka", "the bus"],
     props=[("engine", "Kafka 3.7")])
node(D + "warehouse", "Data warehouse", "Column store for analytics.", aka=["DW"], props=[("engine", "ClickHouse")])
node(D + "docs-bucket", "Documents bucket", "Object storage for invoices and shipping labels.",
     props=[("engine", "S3-compatible object storage")])

# ---------------------------------------------------------------- vendors
V = "vendors/"
node(V + "payrail", "PayRail", "Card payment processor.", props=[("provides", "card payments")])
node(V + "mapwise", "Mapwise", "Maps, traffic and geocoding API.", props=[("provides", "maps and traffic data")])
node(V + "textpilot", "TextPilot", "SMS delivery provider.", props=[("provides", "SMS delivery")])
node(V + "mailcove", "MailCove", "Transactional email provider.", props=[("provides", "email delivery")])

# ---------------------------------------------------------------- customers
C = "customers/"
node(C + "brindle-outdoor", "Brindle Outdoor", "Outdoor gear retailer shipping to 40 stores.",
     props=[("tier", "gold"), ("customer_since", "2021-04")])
node(C + "quayside-grocers", "Quayside Grocers", "Regional grocery chain.", props=[("tier", "gold"), ("customer_since", "2021-06")])
node(C + "okapi-pharma", "Okapi Pharma", "Pharmacy distributor that uses our API directly.",
     props=[("tier", "silver"), ("customer_since", "2022-09")])
node(C + "tern-apparel", "Tern Apparel", "Online clothing brand.", props=[("tier", "bronze"), ("customer_since", "2023-03")])
node(C + "halyard-marine", "Halyard Marine", "Boat parts supplier.", props=[("tier", "silver"), ("customer_since", "2022-01")])
node(C + "juniper-health", "Juniper Health", "Clinic network shipping medical supplies.",
     props=[("tier", "gold"), ("customer_since", "2023-08")])

# ---------------------------------------------------------------- projects
J = "projects/"
node(J + "ledger-migration", "Ledger migration", "Move all ledger history to the ledger database and drop the old tables.",
     props=[("status", "active"), ("started", "2025-09-01")])
node(J + "eta-v2", "ETA v2", "Second version of the ETA model, using live traffic.",
     props=[("status", "active"), ("started", "2026-02-01")])
node(J + "driver-app-rewrite", "Driver app rewrite", "Rebuild of the driver app backend API.",
     props=[("status", "done"), ("started", "2024-11-01"), ("finished", "2025-11-30")])
node(J + "sso-rollout", "SSO rollout", "Single sign-on for the portal and internal tools.",
     props=[("status", "active"), ("started", "2025-05-15")])
node(J + "kafka-upgrade", "Kafka upgrade", "Upgrade of the event bus to Kafka 3.7.",
     props=[("status", "done"), ("started", "2024-03-01"), ("finished", "2024-05-31")])
node(J + "invoice-rewrite", "Invoice rewrite", "Replace the legacy invoicer with the invoice worker.",
     props=[("status", "done"), ("started", "2023-09-01"), ("finished", "2024-03-31")])

# ---------------------------------------------------------------- incidents
I = "incidents/"
node(I + "inc-2024-011", "INC-2024-011", "Invoices emailed twice to 300 customers.",
     props=[("date", "2024-02-14"), ("severity", "sev2")])
node(I + "inc-2024-027", "INC-2024-027", "Event delivery stalled during the Kafka upgrade.",
     props=[("date", "2024-05-20"), ("severity", "sev1")])
node(I + "inc-2024-040", "INC-2024-040", "ETA predictions late by about 20 minutes.",
     props=[("date", "2024-08-03"), ("severity", "sev3")])
node(I + "inc-2025-006", "INC-2025-006", "Driver SMS alerts delayed by up to an hour.",
     props=[("date", "2025-01-22"), ("severity", "sev2")])
node(I + "inc-2025-019", "INC-2025-019", "Logins failing in the customer portal and admin console.",
     props=[("date", "2025-04-09"), ("severity", "sev1")],
     notes="Redis ran out of memory after a config change removed the eviction policy. Fixed by restoring allkeys-lru. "
           "Follow-up: alert when Redis memory passes 80%.")
node(I + "inc-2025-033", "INC-2025-033", "Duplicate ledger entries for refunds.",
     props=[("date", "2025-07-15"), ("severity", "sev2")])
node(I + "inc-2026-004", "INC-2026-004", "Map tiles missing on the tracking page.",
     props=[("date", "2026-01-30"), ("severity", "sev3")])
node(I + "inc-2026-021", "INC-2026-021", "Card payments failing at checkout.",
     props=[("date", "2026-06-11"), ("severity", "sev1")])

# ---------------------------------------------------------------- decisions
A = "decisions/"
node(A + "adr-003", "ADR-003", "Keep ledger tables in the main database.", props=[("date", "2021-05-10"), ("status", "superseded")])
node(A + "adr-007", "ADR-007", "Move the ledger to its own Postgres cluster.", props=[("date", "2023-04-02"), ("status", "accepted")])
node(A + "adr-009", "ADR-009", "Use Kafka as the event bus for all services.", props=[("date", "2022-03-15"), ("status", "accepted")])
node(A + "adr-012", "ADR-012", "Move the ETA model to the Data team.", props=[("date", "2024-06-01"), ("status", "accepted")])
node(A + "adr-015", "ADR-015", "Retire the legacy invoicer.", props=[("date", "2024-01-10"), ("status", "accepted")])
node(A + "adr-018", "ADR-018", "Single sign-on for all internal tools.", props=[("date", "2025-05-02"), ("status", "accepted")])

# ---------------------------------------------------------------- relationships
# (src, rel, dst, from, until)   until = last day true; None = still true
E = []


def rel(src, r, dst, frm=None, until=None):
    E.append((src, r, dst, frm, until))


def team(person, t, frm, until=None):
    rel(P + person, "member_of", T + t, frm, until)


def boss(person, manager, frm, until=None):
    rel(P + person, "reports_to", P + manager, frm, until)


# membership and team leads
for person, t, frm in [("victor-almeida", "customer-success", "2020-09-01"), ("deepa-raman", "payments", "2022-01-01"),
                       ("tomas-herrera", "platform", "2020-06-01"), ("grace-liu", "routing", "2020-03-01"),
                       ("kwame-asante", "mobile", "2021-01-15"), ("ingrid-solberg", "data", "2021-09-01"),
                       ("rafael-duarte", "customer-tools", "2024-03-01")]:
    team(person, t, frm)
    rel(P + person, "leads", T + t, frm)
rel(P + "grace-liu", "leads", T + "customer-tools", "2022-05-01", "2024-02-29")

team("alice-chen", "routing", "2021-03-01", "2023-05-31")
team("alice-chen", "payments", "2023-06-01")
team("ben-okafor", "payments", "2022-01-10")
team("sam-patel", "payments", "2022-02-01", "2024-09-30")
team("sam-patel", "platform", "2024-10-01")
team("chloe-ng", "payments", "2024-01-15")
team("priya-natarajan", "routing", "2020-11-01", "2023-12-31")
team("priya-natarajan", "data", "2024-01-01")
team("jonas-weber", "routing", "2022-08-01")
team("lucia-romero", "routing", "2023-03-01")
team("hiro-tanaka", "platform", "2021-05-01")
team("fatima-zahra", "platform", "2022-03-01")
team("owen-price", "platform", "2023-09-01", "2025-06-30")
team("owen-price", "mobile", "2025-07-01")
team("nadia-haddad", "mobile", "2021-07-01")
team("leo-martin", "mobile", "2024-04-01")
team("mei-lin", "mobile", "2022-10-01")
team("arjun-mehta", "data", "2022-06-01")
team("sofia-rossi", "data", "2023-02-01")
team("daniel-kim", "customer-tools", "2022-05-01")
team("emma-johansson", "customer-tools", "2024-06-01")
team("hannah-brooks", "customer-success", "2021-02-01")
team("paulo-mendes", "customer-success", "2022-11-01")
team("yuki-sato", "customer-success", "2023-01-01")

# reporting lines
boss("marta-kowalski", "ruth-abara", "2019-01-01")
boss("victor-almeida", "ruth-abara", "2020-09-01")
for m, frm in [("deepa-raman", "2022-01-01"), ("tomas-herrera", "2020-06-01"), ("grace-liu", "2020-03-01"),
               ("kwame-asante", "2021-01-15"), ("ingrid-solberg", "2021-09-01"), ("rafael-duarte", "2024-03-01")]:
    boss(m, "marta-kowalski", frm)
boss("alice-chen", "grace-liu", "2021-03-01", "2023-05-31")
boss("alice-chen", "deepa-raman", "2023-06-01")
boss("ben-okafor", "deepa-raman", "2022-01-10")
boss("sam-patel", "deepa-raman", "2022-02-01", "2024-09-30")
boss("sam-patel", "tomas-herrera", "2024-10-01")
boss("chloe-ng", "deepa-raman", "2024-01-15")
boss("priya-natarajan", "grace-liu", "2020-11-01", "2023-12-31")
boss("priya-natarajan", "ingrid-solberg", "2024-01-01")
boss("jonas-weber", "grace-liu", "2022-08-01")
boss("lucia-romero", "grace-liu", "2023-03-01")
boss("hiro-tanaka", "tomas-herrera", "2021-05-01")
boss("fatima-zahra", "tomas-herrera", "2022-03-01")
boss("owen-price", "tomas-herrera", "2023-09-01", "2025-06-30")
boss("owen-price", "kwame-asante", "2025-07-01")
boss("nadia-haddad", "kwame-asante", "2021-07-01")
boss("leo-martin", "kwame-asante", "2024-04-01")
boss("mei-lin", "kwame-asante", "2022-10-01")
boss("arjun-mehta", "ingrid-solberg", "2022-06-01")
boss("sofia-rossi", "ingrid-solberg", "2023-02-01")
boss("daniel-kim", "grace-liu", "2022-05-01", "2024-02-29")
boss("daniel-kim", "rafael-duarte", "2024-03-01")
boss("emma-johansson", "rafael-duarte", "2024-06-01")
boss("hannah-brooks", "victor-almeida", "2021-02-01")
boss("paulo-mendes", "victor-almeida", "2022-11-01")
boss("yuki-sato", "victor-almeida", "2023-01-01")

# ownership
for s, t in [("api-gateway", "platform"), ("auth-service", "platform"), ("billing-api", "payments"),
             ("ledger-service", "payments"), ("invoice-worker", "payments"), ("legacy-invoicer", "payments"),
             ("route-planner", "routing"), ("tracking-service", "routing"), ("driver-app-backend", "mobile"),
             ("notifications", "platform"), ("email-sender", "platform"), ("sms-gateway", "platform"),
             ("admin-console", "customer-tools"), ("feature-store", "data"), ("warehouse-loader", "data")]:
    rel(S + s, "owned_by", T + t)
rel(S + "eta-predictor", "owned_by", T + "routing", "2021-04-01", "2024-06-30")
rel(S + "eta-predictor", "owned_by", T + "data", "2024-07-01")
rel(S + "customer-portal", "owned_by", T + "routing", "2020-10-01", "2022-04-30")
rel(S + "customer-portal", "owned_by", T + "customer-tools", "2022-05-01")
for d, t in [("main-db", "platform"), ("ledger-db", "payments"), ("redis-cache", "platform"),
             ("events-bus", "platform"), ("warehouse", "data"), ("docs-bucket", "platform")]:
    rel(D + d, "owned_by", T + t)

# dependencies


def dep(s, target, frm=None, until=None):
    rel(S + s, "depends_on", target, frm, until)


dep("api-gateway", S + "auth-service")
dep("api-gateway", D + "redis-cache")
dep("auth-service", D + "main-db")
dep("auth-service", D + "redis-cache")
dep("billing-api", S + "ledger-service")
dep("billing-api", S + "auth-service")
dep("billing-api", V + "payrail")
dep("ledger-service", D + "main-db", None, "2023-06-30")
dep("ledger-service", D + "ledger-db", "2023-07-01")
dep("ledger-service", D + "events-bus")
dep("invoice-worker", S + "ledger-service")
dep("invoice-worker", S + "email-sender")
dep("invoice-worker", D + "docs-bucket")
dep("legacy-invoicer", D + "main-db", None, "2024-03-31")
dep("legacy-invoicer", S + "email-sender", None, "2024-03-31")
dep("route-planner", V + "mapwise")
dep("route-planner", D + "main-db")
dep("route-planner", S + "eta-predictor")
dep("eta-predictor", S + "feature-store")
dep("tracking-service", D + "events-bus")
dep("tracking-service", D + "main-db")
dep("tracking-service", V + "mapwise")
dep("driver-app-backend", S + "api-gateway")
dep("driver-app-backend", S + "route-planner")
dep("driver-app-backend", S + "notifications")
dep("notifications", S + "sms-gateway")
dep("notifications", S + "email-sender")
dep("notifications", D + "events-bus")
dep("email-sender", V + "mailcove")
dep("sms-gateway", V + "textpilot")
dep("customer-portal", S + "api-gateway")
dep("customer-portal", S + "tracking-service")
dep("customer-portal", S + "billing-api")
dep("admin-console", S + "api-gateway")
dep("admin-console", S + "auth-service")
dep("feature-store", D + "warehouse")
dep("feature-store", D + "redis-cache")
dep("warehouse-loader", D + "events-bus")
dep("warehouse-loader", D + "warehouse")

# customers
rel(C + "brindle-outdoor", "managed_by", P + "hannah-brooks", "2021-04-01")
rel(C + "quayside-grocers", "managed_by", P + "hannah-brooks", "2021-06-01", "2022-12-31")
rel(C + "quayside-grocers", "managed_by", P + "paulo-mendes", "2023-01-01")
rel(C + "okapi-pharma", "managed_by", P + "hannah-brooks", "2022-09-01", "2022-12-31")
rel(C + "okapi-pharma", "managed_by", P + "yuki-sato", "2023-01-01")
rel(C + "tern-apparel", "managed_by", P + "paulo-mendes", "2023-03-01")
rel(C + "halyard-marine", "managed_by", P + "hannah-brooks", "2022-01-01")
rel(C + "juniper-health", "managed_by", P + "yuki-sato", "2023-08-01")
for c, services in [("brindle-outdoor", ["customer-portal", "tracking-service", "billing-api"]),
                    ("quayside-grocers", ["customer-portal", "tracking-service"]),
                    ("okapi-pharma", ["api-gateway", "tracking-service"]),
                    ("tern-apparel", ["customer-portal"]),
                    ("halyard-marine", ["api-gateway", "billing-api"]),
                    ("juniper-health", ["customer-portal", "tracking-service", "billing-api"])]:
    for s in services:
        rel(C + c, "uses", S + s)

# projects
for proj, lead, members, changes in [
    ("ledger-migration", "alice-chen", ["ben-okafor", "chloe-ng", "fatima-zahra"],
     [S + "ledger-service", D + "ledger-db", S + "billing-api"]),
    ("eta-v2", "priya-natarajan", ["sofia-rossi", "jonas-weber"], [S + "eta-predictor", S + "feature-store"]),
    ("driver-app-rewrite", "nadia-haddad", ["leo-martin", "mei-lin", "owen-price"], [S + "driver-app-backend"]),
    ("sso-rollout", "hiro-tanaka", ["sam-patel", "daniel-kim"],
     [S + "auth-service", S + "admin-console", S + "customer-portal"]),
    ("kafka-upgrade", "fatima-zahra", ["hiro-tanaka"], [D + "events-bus"]),
    ("invoice-rewrite", "ben-okafor", ["chloe-ng"], [S + "invoice-worker", S + "legacy-invoicer"]),
]:
    rel(P + lead, "leads", J + proj)
    for m in members:
        rel(P + m, "works_on", J + proj)
    for c in changes:
        rel(J + proj, "changes", c)

# incidents
for inc, affected, cause, commander, responders in [
    ("inc-2024-011", [S + "invoice-worker"], S + "invoice-worker", "ben-okafor", ["chloe-ng", "sam-patel"]),
    ("inc-2024-027", [D + "events-bus", S + "tracking-service", S + "notifications"], J + "kafka-upgrade",
     "fatima-zahra", ["hiro-tanaka", "jonas-weber"]),
    ("inc-2024-040", [S + "eta-predictor"], S + "feature-store", "priya-natarajan", ["arjun-mehta"]),
    ("inc-2025-006", [S + "sms-gateway", S + "notifications"], V + "textpilot", "fatima-zahra", ["mei-lin"]),
    ("inc-2025-019", [S + "auth-service", S + "customer-portal", S + "admin-console"], D + "redis-cache",
     "hiro-tanaka", ["sam-patel", "daniel-kim", "fatima-zahra"]),
    ("inc-2025-033", [S + "ledger-service", S + "billing-api"], D + "ledger-db", "alice-chen", ["ben-okafor", "chloe-ng"]),
    ("inc-2026-004", [S + "tracking-service"], V + "mapwise", "lucia-romero", ["jonas-weber"]),
    ("inc-2026-021", [S + "billing-api"], V + "payrail", "chloe-ng", ["alice-chen", "ben-okafor", "sam-patel"]),
]:
    for a in affected:
        rel(I + inc, "affected", a)
    rel(I + inc, "caused_by", cause)
    rel(I + inc, "commanded_by", P + commander)
    for r in responders:
        rel(P + r, "responded_to", I + inc)

# decisions
for adr, deciders, applies in [
    ("adr-003", ["marta-kowalski"], [S + "ledger-service", D + "main-db"]),
    ("adr-007", ["deepa-raman", "alice-chen"], [S + "ledger-service", D + "ledger-db"]),
    ("adr-009", ["tomas-herrera"], [D + "events-bus"]),
    ("adr-012", ["marta-kowalski", "ingrid-solberg"], [S + "eta-predictor"]),
    ("adr-015", ["deepa-raman"], [S + "legacy-invoicer", S + "invoice-worker"]),
    ("adr-018", ["hiro-tanaka", "rafael-duarte"], [S + "auth-service", S + "admin-console"]),
]:
    for d in deciders:
        rel(A + adr, "decided_by", P + d)
    for a in applies:
        rel(A + adr, "applies_to", a)
rel(A + "adr-007", "supersedes", A + "adr-003")


def check_world():
    for src, r, dst, frm, until in E:
        assert src in N, src
        assert dst in N, dst
        assert r in RELS, r
    return len(N), len(E)


if __name__ == "__main__":
    print("things: %d, relationships: %d" % check_world())
