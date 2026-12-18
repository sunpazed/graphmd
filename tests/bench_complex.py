#!/usr/bin/env python3
"""Complex questions, answered by basic tools and by the app, with answers checked against the world data.

  uv run --with tiktoken python tests/bench_complex.py <work-dir> [--small-only]

The questions need several relationships in a row, dates, counting, or a scan of a whole type.
The way of working is the same as in tests/bench_query.py: scripted solvers, one answer per question,
every answer compared with the answer computed straight from tests/world.py.

  basic         open a file, list a folder; follow the README rules
  app           the commands of tools/graphmd.py, one step at a time (before --transitive and --within)
  app, options  the same, with --transitive, --within, several keys after --to and --from, --to-prop,
                --from-prop, and counts (--count-in with --sort and --top)

Questions marked "scan" start from every entity of a type, so their cost grows with the store.
The others start from one named entity, so their cost should not.
"""

import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402
import scale  # noqa: E402
from bench_query import App, Basic  # noqa: E402
from world import E, N  # noqa: E402

K = build.key
CSV = lambda keys: ",".join(sorted(keys))  # noqa: E731


def names(keys):
    """A set of keys as one line, in order, each once."""
    return ", ".join(sorted(set(keys)))


QUESTIONS = [
    ("X1", "chain", "Which teams own the systems that Okapi Pharma depends on: the services it uses, and what those services need, at any depth?"),
    ("X2", "chain", "If Mapwise failed, which teams own a service that would be affected, directly or through other services?"),
    ("X3", "dates", "On 2024-01-15, who led the team that owned the ETA predictor?"),
    ("X4", "scan", "Which three teams have the most current members, and how many does each have? Break ties by key."),
    ("X5", "scan", "Which teams have a current member who responded to, or commanded, a sev1 incident?"),
    ("X6", "scan", "Which customer-facing services do not depend on the Auth service, directly or indirectly?"),
    ("X7", "scan", "Which people are account manager for more than one customer today, and for which customers?"),
    ("X8", "dates", "Who reported to Grace Liu on 2022-06-01 but does not report to her now, and who is their manager now?"),
    ("X9", "scan", "Which customers use a service that a sev1 incident in 2026 affected?"),
    ("X10", "chain", "Who made the architecture decisions that apply to services the Payments team owns?"),
    ("X11", "chain", "Who is above Priya Natarajan in her management chain, at any level?"),
    ("X12", "chain", "Who has responded to, or commanded, an incident that affected the ledger database or a service that depends on it, at any depth?"),
    ("X13", "chain", "Which people are on a team that owns the Billing API or a system it depends on, at any depth?"),
]


# ---------------------------------------------------------------- the answers, from the world data

def oracle():
    def holds(f, u, day):
        return (u is None) if day is None else ((f is None or f <= day) and (u is None or u >= day))

    out = lambda s, r, day=None: [d for x, rr, d, f, u in E if x == s and rr == r and holds(f, u, day)]  # noqa: E731
    into = lambda d, r, day=None: [x for x, rr, dd, f, u in E if dd == d and rr == r and holds(f, u, day)]  # noqa: E731
    prop = lambda n, k: [p[1] for p in N[n]["props"] if p[0] == k]  # noqa: E731

    def closure(start, step):
        seen, todo = set(), [start]
        while todo:
            for n in step(todo.pop()):
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
        return seen

    down = lambda n: out(n, "depends_on")  # noqa: E731
    up = lambda n: into(n, "depends_on")  # noqa: E731
    a = {}
    reach = set(out("customers/okapi-pharma", "uses"))
    reach |= {d for s in list(reach) for d in closure(s, down)}
    a["X1"] = names(K(t) for n in reach for t in out(n, "owned_by"))
    hit = closure("vendors/mapwise", up)
    a["X2"] = names(K(t) for n in hit for t in out(n, "owned_by"))
    team = out("services/eta-predictor", "owned_by", "2024-01-15")
    a["X3"] = "%s; %s" % (names(K(t) for t in team), names(K(p) for t in team for p in into(t, "leads", "2024-01-15")))
    count = Counter(d for x, r, d, f, u in E if r == "member_of" and u is None)
    a["X4"] = "; ".join("%s %d" % (K(t), c) for t, c in sorted(count.items(), key=lambda kv: (-kv[1], K(kv[0])))[:3])
    sev1 = [i for i in N if i.startswith("incidents/") and "sev1" in prop(i, "severity")]
    people = {p for i in sev1 for p in into(i, "responded_to") + out(i, "commanded_by")}
    a["X5"] = names(K(t) for p in people for t in out(p, "member_of"))
    auth = "services/auth-service"
    a["X6"] = names(K(s) for s in N if s.startswith("services/") and "yes" in prop(s, "customer_facing")
                    and s != auth and auth not in closure(s, down))
    managed = defaultdict(list)
    for c in N:
        if c.startswith("customers/"):
            for p in out(c, "managed_by"):
                managed[p].append(c)
    a["X7"] = "; ".join("%s: %s" % (K(p), names(K(c) for c in cs)) for p, cs in sorted(managed.items(), key=lambda kv: K(kv[0])) if len(cs) > 1)
    g = "people/grace-liu"
    a["X8"] = "; ".join(sorted("%s -> %s" % (K(p), names(K(m) for m in out(p, "reports_to")))
                               for p in into(g, "reports_to", "2022-06-01") if g not in out(p, "reports_to")))
    late = [i for i in sev1 if any(d.startswith("2026") for d in prop(i, "date"))]
    a["X9"] = names(K(c) for i in late for s in out(i, "affected") for c in into(s, "uses"))
    owned = [s for s in into("teams/payments", "owned_by") if s.startswith("services/")]
    a["X10"] = names(K(p) for s in owned for d in into(s, "applies_to") for p in out(d, "decided_by"))
    a["X11"] = names(K(p) for p in closure("people/priya-natarajan", lambda n: out(n, "reports_to")))
    ledger = closure("datastores/ledger-db", up) | {"datastores/ledger-db"}
    a["X12"] = names(K(p) for i in {i for s in ledger for i in into(s, "affected")} for p in into(i, "responded_to") + out(i, "commanded_by"))
    bill = closure("services/billing-api", down) | {"services/billing-api"}
    teams = {t for n in bill for t in out(n, "owned_by")}
    a["X13"] = names(K(p) for t in teams for p in into(t, "member_of"))
    return a


# ---------------------------------------------------------------- basic tools

def basic_solvers(B):
    R = B.resolve
    keys = lambda folder: [folder + "/" + n for n in B.listing(folder)]  # noqa: E731

    def closure(start, step):
        seen, todo = set(), [start]
        while todo:
            for n, f in step(todo.pop()):
                if n not in seen:
                    seen.add(n)
                    todo.append(n)
        return seen

    down = lambda n: B.out(n, "depends_on")  # noqa: E731
    up = lambda n: B.into(n, "depends_on")  # noqa: E731

    def x1():
        used = [d for d, f in B.out(R("Okapi Pharma", "customers"), "uses")]
        reach = set(used) | {d for s in used for d in closure(s, down)}
        return names(t for n in reach for t, f in B.out(n, "owned_by"))

    def x2():
        return names(t for n in closure(R("Mapwise", "vendors"), up) for t, f in B.out(n, "owned_by"))

    def x3():
        team = [t for t, f in B.out(R("ETA model", "services"), "owned_by", "2024-01-15")]
        return "%s; %s" % (names(team), names(p for t in team for p, f in B.into(t, "leads", "2024-01-15")))

    def x4():
        count = {t: len(B.into(t, "member_of")) for t in keys("teams")}
        return "; ".join("%s %d" % (t, c) for t, c in sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))[:3])

    def x5():
        people = set()
        for i in keys("incidents"):
            if "sev1" in B.prop(i, "severity"):
                people |= {p for p, f in B.into(i, "responded_to")} | {p for p, f in B.out(i, "commanded_by")}
        return names(t for p in people for t, f in B.out(p, "member_of"))

    def x6():
        auth = R("Auth service", "services")
        return names(s for s in keys("services") if "yes" in B.prop(s, "customer_facing")
                     and s != auth and auth not in closure(s, down))

    def x7():
        managed = defaultdict(list)
        for c in keys("customers"):
            for p, f in B.out(c, "managed_by"):
                managed[p].append(c)
        return "; ".join("%s: %s" % (p, names(cs)) for p, cs in sorted(managed.items()) if len(cs) > 1)

    def x8():
        g = R("Grace Liu", "people")
        return "; ".join(sorted("%s -> %s" % (p, names(m for m, f in B.out(p, "reports_to")))
                                for p, f in B.into(g, "reports_to", "2022-06-01") if g not in [m for m, f in B.out(p, "reports_to")]))

    def x9():
        customers = set()
        for i in keys("incidents"):
            if "sev1" in B.prop(i, "severity") and any(d.startswith("2026") for d in B.prop(i, "date")):
                customers |= {c for s, f in B.out(i, "affected") for c, g in B.into(s, "uses")}
        return names(customers)

    def x10():
        owned = [s for s, f in B.into(R("Payments team", "teams"), "owned_by") if s.startswith("services/")]
        return names(p for s in owned for d, f in B.into(s, "applies_to") for p, g in B.out(d, "decided_by"))

    def x11():
        return names(closure(R("Priya Natarajan", "people"), lambda n: B.out(n, "reports_to")))

    def x12():
        ledger = R("Ledger database", "datastores")
        hit = closure(ledger, up) | {ledger}
        incidents = {i for s in hit for i, f in B.into(s, "affected")}
        return names(p for i in incidents for p in [x for x, f in B.into(i, "responded_to")] + [x for x, f in B.out(i, "commanded_by")])

    def x13():
        bill = R("Billing API", "services")
        teams = {t for n in closure(bill, down) | {bill} for t, f in B.out(n, "owned_by")}
        return names(p for t in teams for p, f in B.into(t, "member_of"))

    return {k: v for k, v in locals().items() if k[0] == "x" and k[1:].isdigit()}


# ---------------------------------------------------------------- the app

def app_solvers(A, more=False):
    """One step at a time; with `more`, the options added for several steps and several keys."""
    def closure(start, rel, direction):
        """Everything reached by following `rel`; one command per step unless --transitive is used."""
        starts = [start] if isinstance(start, str) else list(start)
        if more:
            return set(A.query("--rel", rel, "--" + direction, CSV(starts), "--transitive"))
        seen, todo = set(), starts
        while todo:
            n = todo.pop()
            for k in A.query("--rel", rel, "--" + direction, n):
                if k not in seen:
                    seen.add(k)
                    todo.append(k)
        return seen

    def each(rel, direction, group, *flags, **kw):
        """Entities for several keys at once, or one command for each key without the option."""
        group = sorted(group)
        if not group:
            return set()
        if more:
            return set(A.query("--rel", rel, "--" + direction, CSV(group), *flags))
        return {k for g in group for k in A.query("--rel", rel, "--" + direction, g, *flags)}

    def x1():
        used = A.query("--rel", "uses", "--from", "Okapi Pharma")
        reach = set(used) | closure(used, "depends_on", "from")
        return names(each("owned_by", "from", reach))

    def x2():
        hit = closure("Mapwise", "depends_on", "to")
        return names(each("owned_by", "from", hit))

    def x3():
        team = A.query("--rel", "owned_by", "--from", "ETA model", "--on", "2024-01-15")
        return "%s; %s" % (names(team), names(each("leads", "to", team, "--on", "2024-01-15")))

    def x4():
        if more:
            rows = [l.split() for l in A.run("query", "--type", "teams", "--count-in", "member_of", "--sort", "count", "--top", "3")
                    if l and not l.startswith(" ")]
            return "; ".join("%s %s" % (r[0], r[1].split("=")[1]) for r in rows if len(r) > 1 and r[1].startswith("count="))
        count = Counter()
        for k, facts in A.why("--type", "people", "--rel", "member_of"):
            count.update(f.other for f in facts)
        return "; ".join("%s %d" % (t, c) for t, c in sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))[:3])

    def x5():
        if more:
            people = set(A.query("--type", "people", "--rel", "responded_to", "--to-prop", "severity=sev1")) | \
                set(A.query("--type", "people", "--rel", "commanded_by", "--from-prop", "severity=sev1"))
            return names(each("member_of", "from", people))
        incidents = A.query("--type", "incidents", "--prop", "severity=sev1")
        people = set()
        for i in incidents:
            people |= set(A.query("--rel", "responded_to", "--to", i)) | set(A.query("--rel", "commanded_by", "--from", i))
        return names(each("member_of", "from", people))

    def x6():
        facing = set(A.query("--type", "services", "--prop", "customer_facing=yes"))
        auth = "services/auth-service"
        return names(facing - closure(auth, "depends_on", "to") - {auth})

    def x7():
        managed = defaultdict(list)
        for c, facts in A.why("--type", "customers", "--rel", "managed_by"):
            for f in facts:
                managed[f.other].append(c)
        return "; ".join("%s: %s" % (p, names(cs)) for p, cs in sorted(managed.items()) if len(cs) > 1)

    def x8():
        g = "people/grace-liu"
        before = A.query("--rel", "reports_to", "--to", g, "--on", "2022-06-01")
        out = []
        if more and before:
            for p, facts in A.why("--type", "people", "--within", CSV(before), "--rel", "reports_to"):
                if g not in [f.other for f in facts]:
                    out.append("%s -> %s" % (p, names(f.other for f in facts)))
        else:
            for p in before:
                now = A.query("--rel", "reports_to", "--from", p)
                if g not in now:
                    out.append("%s -> %s" % (p, names(now)))
        return "; ".join(sorted(out))

    def x9():
        sev1 = set(A.query("--type", "incidents", "--prop", "severity=sev1"))
        dated = {k for k, facts in A.why("--type", "incidents", "--prop", "date") if any(f.value.startswith("2026") for f in facts)}
        late = sev1 & dated
        return names(each("uses", "to", each("affected", "from", late)))

    def x10():
        owned = A.query("--rel", "owned_by", "--to", "Payments team", "--type", "services")
        return names(each("decided_by", "from", each("applies_to", "to", owned)))

    def x11():
        return names(closure("Priya Natarajan", "reports_to", "from"))

    def x12():
        ledger = "datastores/ledger-db"
        hit = closure(ledger, "depends_on", "to") | {ledger}
        incidents = each("affected", "to", hit)
        return names(each("responded_to", "to", incidents) | each("commanded_by", "from", incidents))

    def x13():
        bill = "services/billing-api"
        teams = each("owned_by", "from", closure(bill, "depends_on", "from") | {bill})
        return names(each("member_of", "to", teams))

    return {k: v for k, v in locals().items() if k[0] == "x" and k[1:].isdigit()}


# ---------------------------------------------------------------- the run

def run(root, expected):
    rows = []
    for ident, kind, text in QUESTIONS:
        row = dict(id=ident, kind=kind)
        for label, make, solvers in (("basic", Basic, basic_solvers),
                                     ("app", App, lambda t: app_solvers(t, False)),
                                     ("more", App, lambda t: app_solvers(t, True))):
            tool = make(root)
            try:
                got = solvers(tool)[ident.lower()]()
                row[label] = dict(ok=got == expected[ident], got=got, **tool.cost())
            except Exception as err:
                row[label] = dict(ok=False, got="%s: %s" % (type(err).__name__, err), **tool.cost())
        rows.append(row)
    return rows


def report(title, rows, expected):
    print("\n%s" % title)
    print("  %-4s %-5s | %-3s %5s %8s | %-3s %5s %8s %7s | %-3s %5s %8s %7s" % (
        "q", "kind", "ok", "files", "tokens", "ok", "calls", "tokens", "seconds", "ok", "calls", "tokens", "seconds"))
    for r in rows:
        b, a, m = r["basic"], r["app"], r["more"]
        print("  %-4s %-5s | %-3s %5d %8d | %-3s %5d %8d %7.2f | %-3s %5d %8d %7.2f" % (
            r["id"], r["kind"], "yes" if b["ok"] else "NO", b["calls"], b["tokens"], "yes" if a["ok"] else "NO", a["calls"],
            a["tokens"], a["seconds"], "yes" if m["ok"] else "NO", m["calls"], m["tokens"], m["seconds"]))
    for name, pick in (("scan", lambda r: r["kind"] == "scan"), ("other", lambda r: r["kind"] != "scan")):
        sel = [r for r in rows if pick(r)]
        tot = lambda k, w: sum(r[w][k] for r in sel)  # noqa: E731
        print("  %-10s | %-3s %5d %8d | %-3s %5d %8d %7.2f | %-3s %5d %8d %7.2f" % (
            "%s (%d)" % (name, len(sel)), "", tot("calls", "basic"), tot("tokens", "basic"), "", tot("calls", "app"),
            tot("tokens", "app"), tot("seconds", "app"), "", tot("calls", "more"), tot("tokens", "more"), tot("seconds", "more")))
    ok = lambda w: "%d/%d" % (sum(r[w]["ok"] for r in rows), len(rows))  # noqa: E731
    print("  correct: basic %s, app %s, app with options %s" % (ok("basic"), ok("app"), ok("more")))
    for r in rows:
        for label in ("basic", "app", "more"):
            if not r[label]["ok"]:
                print("  FAIL %s %s\n    got:      %.300s\n    expected: %.300s" % (r["id"], label, r[label]["got"], expected[r["id"]]))


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip())
        return 2
    out = os.path.abspath(sys.argv[1])
    build.SPLIT_INDEX = False
    small = build.build(os.path.join(out, "small"), ["gm"])["gm"]
    expected = oracle()
    report("%d things, %d relationships; index in the README" % (len(N), len(E)), run(small, expected), expected)
    if "--small-only" not in sys.argv:
        scale.grow(25)
        build.SPLIT_INDEX = True
        large = build.build(os.path.join(out, "large"), ["gm"])["gm"]
        expected = oracle()
        report("%d things, %d relationships; index split by type" % (len(N), len(E)), run(large, expected), expected)
    return 0


if __name__ == "__main__":
    sys.exit(main())
