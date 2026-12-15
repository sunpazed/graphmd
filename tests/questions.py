"""Test questions with expected answers, computed from the world data.

Each solver walks the world the way an agent would walk the files, so the
Walk object also records which things' files must be opened. tests/static.py
turns that into a read-cost estimate for each format.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from world import E, N  # noqa: E402


class Walk:
    def __init__(self):
        self.opened = []   # things whose files must be read
        self.reverse = []  # relationship names followed from target back to source

    def open(self, nid):
        if nid not in self.opened:
            self.opened.append(nid)

    def out(self, nid, rel, current=True):
        self.open(nid)
        return [(d, f, u) for s, r, d, f, u in E if s == nid and r == rel and (u is None or not current)]

    def into(self, nid, rel, current=True):
        self.open(nid)
        self.reverse.append(rel)
        return [(s, f, u) for s, r, d, f, u in E if d == nid and r == rel and (u is None or not current)]

    def prop(self, nid, key):
        self.open(nid)
        return [p[1] for p in N[nid]["props"] if p[0] == key]


def t(nid):
    return N[nid]["title"]


def names(ids):
    return ", ".join(sorted(t(i) for i in ids))


QUESTIONS = []


def question(qid, kind, text, grading):
    def deco(fn):
        QUESTIONS.append(dict(id=qid, kind=kind, text=text, grading=grading, solve=fn))
        return fn
    return deco


# ------------------------------------------------------------------ set A (used in every iteration)

@question("Q1", "other name; history",
          "Which team owns the ETA model today, and which team owned it before that? When did it change?",
          "Data team now, Routing team before; changed 2024-06-30 / 2024-07-01.")
def q1(w):
    rows = w.out("services/eta-predictor", "owned_by", current=False)
    now = [d for d, f, u in rows if u is None]
    old = [(d, u) for d, f, u in rows if u]
    return "%s now; %s before, until %s" % (names(now), names([o[0] for o in old]), old[0][1])


@question("Q2", "backward, one step",
          "Which services depend directly on the auth service?",
          "Exactly: API gateway, Billing API, Admin console.")
def q2(w):
    return names(s for s, f, u in w.into("services/auth-service", "depends_on"))


@question("Q3", "other name; forward",
          "What does the gateway depend on?",
          "Exactly: Auth service, Redis cache.")
def q3(w):
    return names(d for d, f, u in w.out("services/api-gateway", "depends_on"))


@question("Q4", "two steps",
          "Who is the current manager of the person who commanded incident INC-2025-033?",
          "Deepa Raman (the commander was Alice Chen).")
def q4(w):
    cmd = [d for d, f, u in w.out("incidents/inc-2025-033", "commanded_by")][0]
    return names(d for d, f, u in w.out(cmd, "reports_to")) + " (commander: %s)" % t(cmd)


@question("Q5", "backward, many steps; filter",
          "If the ledger database went down, which customer-facing services would be affected, directly or through other services?",
          "Exactly: Billing API, Customer portal. (Affected but not customer-facing: Ledger service, Invoice worker.)")
def q5(w):
    seen, todo = set(), ["datastores/ledger-db"]
    while todo:
        n = todo.pop()
        for s, f, u in w.into(n, "depends_on"):
            if s not in seen:
                seen.add(s)
                todo.append(s)
    facing = [s for s in seen if "yes" in w.prop(s, "customer_facing")]
    return names(facing) + " (all affected: %s)" % names(seen)


@question("Q6", "history",
          "Which team was Priya Natarajan on in July 2023, and who was Priya's manager then?",
          "Routing team; Grace Liu.")
def q6(w):
    p = "people/priya-natarajan"
    team = [d for d, f, u in w.out(p, "member_of", current=False) if (f or "") <= "2023-07-01" and (u is None or u >= "2023-07-31")]
    boss = [d for d, f, u in w.out(p, "reports_to", current=False) if (f or "") <= "2023-07-01" and (u is None or u >= "2023-07-31")]
    return "%s; %s" % (names(team), names(boss))


@question("Q7", "backward, two steps; count",
          "How many incidents affected services that the Payments team owns today? List them.",
          "3: INC-2024-011, INC-2025-033, INC-2026-021.")
def q7(w):
    owned = [s for s, f, u in w.into("teams/payments", "owned_by") if s.startswith("services/")]
    incs = set()
    for s in owned:
        incs.update(i for i, f, u in w.into(s, "affected"))
    return "%d: %s" % (len(incs), names(incs))


@question("Q8", "path",
          "Find a chain of at most three relationships that connects the customer Okapi Pharma to Fatima Zahra. Name each relationship.",
          "Any valid chain of 3 or fewer, e.g. Okapi Pharma uses API gateway, owned_by Platform team, which Fatima is member_of; "
          "or Okapi uses Tracking service, affected by INC-2024-027, commanded_by Fatima.")
def q8(w):
    # Breadth-first search over current relationships in both directions.
    start, goal = "customers/okapi-pharma", "people/fatima-zahra"
    frontier, prev = [start], {start: None}
    while frontier and goal not in prev:
        nxt = []
        for n in frontier:
            w.open(n)
            for s, r, d, f, u in E:
                if u is not None:
                    continue
                for a, b, arrow in ((s, d, "->"), (d, s, "<-")):
                    if a == n and b not in prev:
                        prev[b] = (n, r, arrow)
                        nxt.append(b)
        frontier = nxt
    path, n = [], goal
    while prev[n]:
        p, r, arrow = prev[n]
        path.append("%s %s %s" % (t(p), r if arrow == "->" else "<-" + r + "-", t(n)))
        n = p
    return " / ".join(reversed(path))


@question("Q9", "forward, many steps; no",
          "Does the driver app backend depend on the ledger database, directly or indirectly?",
          "No.")
def q9(w):
    seen, todo = set(), ["services/driver-app-backend"]
    while todo:
        n = todo.pop()
        if not n.startswith("services/"):
            continue
        for d, f, u in w.out(n, "depends_on"):
            if d not in seen:
                seen.add(d)
                todo.append(d)
    return "yes" if "datastores/ledger-db" in seen else "no"


@question("Q10", "backward; properties",
          "Which decision replaced ADR-003, who made it, and on what date?",
          "ADR-007 (move the ledger to its own Postgres cluster); Deepa Raman and Alice Chen; 2023-04-02.")
def q10(w):
    new = [s for s, f, u in w.into("decisions/adr-003", "supersedes")][0]
    who = names(d for d, f, u in w.out(new, "decided_by"))
    return "%s; %s; %s" % (t(new), who, w.prop(new, "date")[0])


@question("Q11", "history",
          "Who is the account manager for Quayside Grocers now, and who was it before?",
          "Paulo Mendes now (since 2023-01-01); Hannah Brooks before (2021-06-01 to 2022-12-31).")
def q11(w):
    rows = w.out("customers/quayside-grocers", "managed_by", current=False)
    return "%s now; %s before" % (names(d for d, f, u in rows if u is None), names(d for d, f, u in rows if u))


@question("Q12", "backward; filter; many steps",
          "Which people on the Platform team today responded to, or commanded, a sev1 incident?",
          "Exactly: Fatima Zahra, Hiro Tanaka, Sam Patel.")
def q12(w):
    people = [s for s, f, u in w.into("teams/platform", "member_of")]
    hits = []
    for p in people:
        incs = [d for d, f, u in w.out(p, "responded_to")] + [s for s, f, u in w.into(p, "commanded_by")]
        if any("sev1" in w.prop(i, "severity") for i in incs):
            hits.append(p)
    return names(hits)


# ------------------------------------------------------------------ set B (held back until the last iteration)

@question("H1", "backward, many steps",
          "Which customers would notice if Mapwise had an outage? Count a customer if they use a service that depends on Mapwise directly or through other services.",
          "Exactly: Brindle Outdoor, Juniper Health, Okapi Pharma, Quayside Grocers, Tern Apparel (not Halyard Marine).")
def h1(w):
    seen, todo = set(), ["vendors/mapwise"]
    while todo:
        n = todo.pop()
        for s, f, u in w.into(n, "depends_on"):
            if s not in seen:
                seen.add(s)
                todo.append(s)
    custs = set()
    for s in seen:
        custs.update(c for c, f, u in w.into(s, "uses"))
    return names(custs)


@question("H2", "history; backward",
          "Who led the Customer Tools team before Rafael Duarte, and until when?",
          "Grace Liu, until 2024-02-29.")
def h2(w):
    rows = w.into("teams/customer-tools", "leads", current=False)
    return "; ".join("%s until %s" % (t(s), u) for s, f, u in rows if u)


@question("H3", "forward, two steps",
          "Which projects is Fatima Zahra involved in, and which systems does each of them change?",
          "Kafka upgrade (she leads it): Event bus. Ledger migration (works on it): Ledger service, Ledger database, Billing API.")
def h3(w):
    p = "people/fatima-zahra"
    projs = [d for d, f, u in w.out(p, "leads")] + [d for d, f, u in w.out(p, "works_on")]
    return "; ".join("%s: %s" % (t(j), names(d for d, f, u in w.out(j, "changes"))) for j in projs)


@question("H4", "backward; history",
          "Who used to report to Grace Liu but no longer does?",
          "Exactly: Alice Chen, Daniel Kim, Priya Natarajan.")
def h4(w):
    return names(s for s, f, u in w.into("people/grace-liu", "reports_to", current=False) if u)


@question("H5", "pattern",
          "Which incidents were caused by a vendor, and which vendor caused each one?",
          "INC-2025-006 TextPilot; INC-2026-004 Mapwise; INC-2026-021 PayRail.")
def h5(w):
    out = []
    for v in [n for n in N if n.startswith("vendors/")]:
        for s, f, u in w.into(v, "caused_by"):
            out.append("%s %s" % (t(s), t(v)))
    return "; ".join(sorted(out))


@question("H6", "backward, two steps",
          "Which teams own a service that depends on the event bus?",
          "Exactly: Data team, Payments team, Platform team, Routing team.")
def h6(w):
    teams = set()
    for s, f, u in w.into("datastores/events-bus", "depends_on"):
        teams.update(d for d, f2, u2 in w.out(s, "owned_by"))
    return names(teams)


def answer_key(ids=None):
    rows = []
    for q in QUESTIONS:
        if ids and q["id"] not in ids:
            continue
        w = Walk()
        rows.append((q, q["solve"](w), w))
    return rows


if __name__ == "__main__":
    for q, ans, w in answer_key():
        print("%-4s %s\n     expected: %s\n     solver:   %s\n     files to open: %d, backward steps: %d\n"
              % (q["id"], q["text"], q["grading"], ans, len(w.opened), len(w.reverse)))
