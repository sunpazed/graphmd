"""The key test world: Meridian Labs, a fictional research company with staff and offices in many countries.

Used to compare three ways of making keys from names (tests/keys_test.py):
  A  letters as written:                  tomás-herrera, ελένη-παππά, 田中太郎
  B  accents removed from Latin letters:  tomas-herrera, ελένη-παππά, 田中太郎
  C  everything in Latin letters:         tomas-herrera, eleni-pappa, tanaka-taro

Each thing has `key` (option A) and, where its name is not in Latin letters, `latin` (option C).
Option B is made from option A by tests/build.py. Dates: `from` is the first day, `until` the last.
"""

TODAY = "2026-12-15"

TYPES = {
    "people": ("person", "someone who works at Meridian Labs"),
    "teams": ("team", "a team at Meridian Labs"),
    "offices": ("office", "a Meridian Labs office"),
    "projects": ("project", "a research project"),
}

RELS = {
    "member_of": ("person", "team", "belongs to the team"),
    "leads": ("person", "team or project", "manages the team, or leads the project"),
    "reports_to": ("person", "person", "has this person as their manager"),
    "based_in": ("person", "office", "works from this office"),
    "works_on": ("person", "project", "works on the project"),
}

N = {}


def node(folder, key, title, summary, aka=(), props=(), latin=None):
    N[folder + "/" + key] = dict(title=title, summary=summary, aka=list(aka), props=list(props), notes="",
                                 key=key, latin=latin)


P, T, O, J = "people/", "teams/", "offices/", "projects/"

# ---------------------------------------------------------------- people
node("people", "sam-patel", "Sam Patel", "Head of research.", props=[("role", "head of research")])
node("people", "tomás-herrera", "Tomás Herrera", "Engineering manager.", props=[("role", "engineering manager")])
node("people", "inês-silva", "Inês Silva", "Data lead.", props=[("role", "data lead")])
node("people", "françois-dubois", "François Dubois", "Head of design.", props=[("role", "head of design")])
node("people", "zoë-müller", "Zoë Müller", "Research engineer.", props=[("role", "research engineer")])
node("people", "søren-lund", "Søren Lund", "Data engineer.", props=[("role", "data engineer")])
node("people", "łukasz-wójcik", "Łukasz Wójcik", "Platform engineer.", props=[("role", "platform engineer")])
node("people", "ελένη-παππά", "Ελένη Παππά", "Research scientist.", props=[("role", "research scientist")],
     latin="eleni-pappa")
node("people", "дмитрий-волков", "Дмитрий Волков", "Platform engineer.", aka=["Dima"],
     props=[("role", "platform engineer")], latin="dmitry-volkov")
node("people", "田中太郎", "田中太郎", "Machine learning engineer.", aka=["Taro Tanaka"],
     props=[("role", "machine learning engineer")], latin="tanaka-taro")
node("people", "王芳", "王芳", "Research scientist.", props=[("role", "research scientist")], latin="wang-fang")
node("people", "فاطمة-الزهراء", "فاطمة الزهراء", "Product manager.", props=[("role", "product manager")],
     latin="fatima-al-zahra")
node("people", "नेहा-शर्मा", "नेहा शर्मा", "Data scientist.", props=[("role", "data scientist")], latin="neha-sharma")
node("people", "nguyễn-văn-an", "Nguyễn Văn An", "Data engineer.", props=[("role", "data engineer")])
node("people", "김민준", "김민준", "Platform engineer.", aka=["Minjun Kim"], props=[("role", "platform engineer")],
     latin="kim-min-jun")
node("people", "ana-lúcia-costa", "Ana Lúcia Costa", "Designer.", props=[("role", "designer")])

# ---------------------------------------------------------------- teams
node("teams", "research", "Research team", "Long-term research.")
node("teams", "platform", "Platform team", "Shared computing and tools.")
node("teams", "data", "Data team", "Data collection and pipelines.")
node("teams", "design", "Design team", "Product design and research with users.")

# ---------------------------------------------------------------- offices
node("offices", "london", "London", "Head office, in the United Kingdom.")
node("offices", "são-paulo", "São Paulo", "Office in Brazil.")
node("offices", "zürich", "Zürich", "Office in Switzerland.")
node("offices", "kraków", "Kraków", "Office in Poland.")
node("offices", "東京", "東京", "Office in Japan.", aka=["Tokyo"], latin="tokyo")
node("offices", "αθήνα", "Αθήνα", "Office in Greece.", aka=["Athens"], latin="athens")
node("offices", "москва", "Москва", "Office in Russia.", aka=["Moscow"], latin="moscow")

# ---------------------------------------------------------------- projects
node("projects", "atlas", "Atlas", "A shared map of our research data.")
node("projects", "nordlys", "Nordlys", "Climate models for northern Europe.")
node("projects", "café", "Café", "Tools that help small cafés plan their stock.", latin="cafe")
node("projects", "光", "光", "Sensors that measure light.", aka=["Hikari"], latin="hikari")

# ---------------------------------------------------------------- relationships
E = []


def rel(src, r, dst, frm=None, until=None):
    E.append((src, r, dst, frm, until))


def person(key, team, team_from, boss, office, office_from=None):
    rel(P + key, "member_of", T + team, team_from)
    if boss:
        rel(P + key, "reports_to", P + boss, team_from)
    rel(P + key, "based_in", O + office, office_from or team_from)


person("sam-patel", "research", "2021-01-01", None, "london")
person("tomás-herrera", "platform", "2022-03-01", "sam-patel", "são-paulo")
person("inês-silva", "data", "2021-06-01", "sam-patel", "são-paulo")
person("françois-dubois", "design", "2023-02-01", "sam-patel", "zürich")
person("zoë-müller", "research", "2022-09-01", "sam-patel", "zürich")
rel(P + "zoë-müller", "based_in", O + "london", "2021-04-01", "2022-08-31")
person("søren-lund", "data", "2023-04-01", "inês-silva", "london")
rel(P + "łukasz-wójcik", "member_of", T + "platform", "2022-05-01")
rel(P + "łukasz-wójcik", "reports_to", P + "sam-patel", "2022-05-01", "2022-12-31")
rel(P + "łukasz-wójcik", "reports_to", P + "tomás-herrera", "2023-01-01")
rel(P + "łukasz-wójcik", "based_in", O + "kraków", "2022-05-01")
person("ελένη-παππά", "research", "2021-09-01", "sam-patel", "αθήνα")
rel(P + "дмитрий-волков", "member_of", T + "research", "2022-01-01", "2024-01-31")
rel(P + "дмитрий-волков", "member_of", T + "platform", "2024-02-01")
rel(P + "дмитрий-волков", "reports_to", P + "tomás-herrera", "2024-02-01")
rel(P + "дмитрий-волков", "based_in", O + "москва", "2022-01-01")
person("田中太郎", "research", "2022-11-01", "sam-patel", "東京")
person("王芳", "research", "2023-03-01", "ελένη-παππά", "東京")
rel(P + "فاطمة-الزهراء", "member_of", T + "design", "2022-07-01")
rel(P + "فاطمة-الزهراء", "reports_to", P + "sam-patel", "2022-07-01", "2023-12-31")
rel(P + "فاطمة-الزهراء", "reports_to", P + "françois-dubois", "2024-01-01")
rel(P + "فاطمة-الزهراء", "based_in", O + "london", "2022-07-01")
person("नेहा-शर्मा", "research", "2024-05-01", "ελένη-παππά", "london")
person("nguyễn-văn-an", "data", "2024-08-01", "inês-silva", "são-paulo", "2025-07-01")
rel(P + "nguyễn-văn-an", "based_in", O + "東京", "2024-08-01", "2025-06-30")
person("김민준", "platform", "2025-01-06", "tomás-herrera", "東京")
person("ana-lúcia-costa", "design", "2024-03-01", "françois-dubois", "são-paulo")

rel(P + "sam-patel", "leads", T + "research", "2021-01-01")
rel(P + "tomás-herrera", "leads", T + "platform", "2023-01-01")
rel(P + "inês-silva", "leads", T + "data", "2022-01-01")
rel(P + "françois-dubois", "leads", T + "design", "2024-01-01")
rel(P + "sam-patel", "leads", J + "atlas", "2024-01-01")
rel(P + "ελένη-παππά", "leads", J + "nordlys", "2023-06-01")
rel(P + "田中太郎", "leads", J + "光", "2025-02-01")
rel(P + "فاطمة-الزهراء", "leads", J + "café", "2025-09-01")

rel(P + "田中太郎", "works_on", J + "光", "2025-02-01")
rel(P + "田中太郎", "works_on", J + "atlas", "2024-01-01")
rel(P + "søren-lund", "works_on", J + "atlas", "2024-01-01")
rel(P + "王芳", "works_on", J + "nordlys", "2023-06-01")
rel(P + "नेहा-शर्मा", "works_on", J + "nordlys", "2024-05-01")
rel(P + "فاطمة-الزهراء", "works_on", J + "café", "2025-09-01")
rel(P + "ana-lúcia-costa", "works_on", J + "café", "2025-09-01")
rel(P + "дмитрий-волков", "works_on", J + "atlas", "2024-02-01")


def check_world():
    for src, r, dst, frm, until in E:
        assert src in N and dst in N, (src, dst)
        assert r in RELS, r
        assert not (frm and until) or frm <= until, (src, r, dst)


# ---------------------------------------------------------------- read questions
# Names are spelled the way people type them: without accents, in Latin letters, or in their own script.
QUESTIONS = [
    ("K1", "Who does Tomas Herrera report to?", "Sam Patel"),
    ("K2", "Which office is Zoe Muller based in now, and where was Zoe based before that?", "Zürich now; London before"),
    ("K3", "Who is based in the Sao Paulo office today?",
     "Tomás Herrera, Inês Silva, Nguyễn Văn An, Ana Lúcia Costa (exactly these four)"),
    ("K4", "Who leads the team that Dmitry Volkov is a member of today?", "Tomás Herrera (Platform team)"),
    ("K5", "Which projects does 田中太郎 work on?", "光 (Hikari) and Atlas"),
    ("K6", "Who works from the Tokyo office today?", "田中太郎, 王芳, 김민준 (exactly these three; not Nguyễn Văn An)"),
    ("K7", "Who reports to Eleni Pappa?", "王芳 and नेहा शर्मा"),
    ("K8", "Which team is Nguyen Van An in, and who else is in that team today?",
     "Data team; Inês Silva and Søren Lund"),
    ("K9", "Who works on the Cafe project, and who leads it?",
     "Works on: فاطمة الزهراء and Ana Lúcia Costa; leads: فاطمة الزهراء"),
    ("K10", "Who does Lukasz Wojcik report to now, and which office is that person based in?",
     "Tomás Herrera, São Paulo"),
    ("K11", "What is Fatima al-Zahra's role, and who is Fatima's manager?", "Product manager; François Dubois"),
    ("K12", "Who leads the Hikari project?", "田中太郎"),
]

# ---------------------------------------------------------------- write updates
UPDATES = """1. Zoe Muller moved from the Zurich office to the Krakow office on 2026-12-01.
2. New person: Joaquín Pérez, a data analyst. Joined the Data team on 2026-12-01, works from the Sao Paulo office and reports to Ines Silva.
3. New person: 佐藤花子 (Hanako Sato), an engineer. Joined the Platform team on 2026-12-01 and reports to 田中太郎.
4. Dmitry Volkov also works on the Nordlys project, from 2026-12-10.
5. New person: Øystein Berg, a designer. Joined the Design team on 2026-12-05 and works from the Athens office.
6. Correction: Søren Lund never worked on the Atlas project. That record was a mistake."""

# Keys the new people should get under each option. Option C accepts either order of a Japanese name.
NEW_KEYS = {
    "Joaquín Pérez": {"A": {"joaquín-pérez"}, "B": {"joaquin-perez"}, "C": {"joaquin-perez"}},
    "佐藤花子": {"A": {"佐藤花子"}, "B": {"佐藤花子"}, "C": {"sato-hanako", "hanako-sato"}},
    "Øystein Berg": {"A": {"øystein-berg"}, "B": {"oystein-berg"}, "C": {"oystein-berg"}},
}

# Expected facts after the updates: (source title, relationship, target title, state, first or last day).
# state: current, ended (struck out with an end date) or wrong (struck out with !).
EXPECTED = [
    ("U1a Zoë leaves Zürich", "Zoë Müller", "based_in", "Zürich", "ended", {"2026-11-30", "2026-12-01"}),
    ("U1b Zoë joins Kraków", "Zoë Müller", "based_in", "Kraków", "current", {"2026-12-01"}),
    ("U2a Joaquín in Data", "Joaquín Pérez", "member_of", "Data team", "current", {"2026-12-01"}),
    ("U2b Joaquín in São Paulo", "Joaquín Pérez", "based_in", "São Paulo", "current", None),
    ("U2c Joaquín reports to Inês", "Joaquín Pérez", "reports_to", "Inês Silva", "current", None),
    ("U3a 佐藤花子 in Platform", "佐藤花子", "member_of", "Platform team", "current", {"2026-12-01"}),
    ("U3b 佐藤花子 reports to 田中太郎", "佐藤花子", "reports_to", "田中太郎", "current", None),
    ("U4 Дмитрий works on Nordlys", "Дмитрий Волков", "works_on", "Nordlys", "current", {"2026-12-10"}),
    ("U5a Øystein in Design", "Øystein Berg", "member_of", "Design team", "current", {"2026-12-05"}),
    ("U5b Øystein in Αθήνα", "Øystein Berg", "based_in", "Αθήνα", "current", None),
    ("U6 Søren never on Atlas", "Søren Lund", "works_on", "Atlas", "wrong", None),
]
