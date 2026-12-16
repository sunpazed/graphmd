#!/usr/bin/env python3
"""Score a store after an agent applied the updates in tests/prompts/write.md.

  python3 tests/write_check.py <store-root> [--new-person]

With --new-person, also checks update 5 of tests/prompts/write-901.md: a new
person, Lucía Fernández, with the key people/lucía-fernández, indexed in the
index part that holds that key when the people index is split.

Compares the store with the original world plus the expected changes, and runs
the graphmd checker. Works for both graphmd variants (gm and gm1).
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import graphmd  # noqa: E402
from build import key as world_key  # noqa: E402
from world import E, N  # noqa: E402


def key(nid):
    """Store key for a world id; things the updates add keep their id."""
    return world_key(nid) if nid in N else nid

P, T, S, D, I, C = "people/", "teams/", "services/", "datastores/", "incidents/", "customers/"

# Each expected change: (label, src, rel, dst, state, dates that count as right)
#   state: "current", "ended" (struck out with until), "wrong" (struck out with wrong)
EXPECTED = [
    ("1a Sam leaves Platform", P + "sam-patel", "member_of", T + "platform", "ended", {"2026-11-30", "2026-12-01"}),
    ("1b Sam joins Payments", P + "sam-patel", "member_of", T + "payments", "current", {"2026-12-01"}),
    ("1c Sam stops reporting to Tomás", P + "sam-patel", "reports_to", P + "tomas-herrera", "ended", {"2026-11-30", "2026-12-01"}),
    ("1d Sam reports to Deepa", P + "sam-patel", "reports_to", P + "deepa-raman", "current", {"2026-12-01"}),
    ("2a incident affected gateway", I + "inc-2026-030", "affected", S + "api-gateway", "current", None),
    ("2b incident caused by billing", I + "inc-2026-030", "caused_by", S + "billing-api", "current", None),
    ("2c incident commanded by Hiro", I + "inc-2026-030", "commanded_by", P + "hiro-tanaka", "current", None),
    ("2d Chloe responded", P + "chloe-ng", "responded_to", I + "inc-2026-030", "current", None),
    ("3a Yuki record marked wrong", C + "okapi-pharma", "managed_by", P + "yuki-sato", "wrong", None),
    ("3b Paulo manages Okapi", C + "okapi-pharma", "managed_by", P + "paulo-mendes", "current", {"2023-01-01"}),
    ("4a tracking stops using main-db", S + "tracking-service", "depends_on", D + "main-db", "ended", {"2026-12-04", "2026-12-05"}),
    ("4b tracking uses tracking-db", S + "tracking-service", "depends_on", D + "tracking-db", "current", {"2026-12-05"}),
    ("4c Routing owns tracking-db", D + "tracking-db", "owned_by", T + "routing", "current", None),
]
NEW_THINGS = [I + "inc-2026-030", D + "tracking-db"]
NEW_PROPS = [(I + "inc-2026-030", "date", "2026-12-10"), (I + "inc-2026-030", "severity", "sev2"),
             (D + "tracking-db", "engine", "Postgres 16")]


def state_of(f):
    if f.wrong:
        return "wrong"
    return "ended" if f.ended else "current"


NEW_PERSON = P + "lucía-fernández"
NEW_PERSON_FACTS = [
    ("5a Lucía joins Data", NEW_PERSON, "member_of", T + "data", "current", {"2026-12-14"}),
    ("5b Lucía reports to Ingrid", NEW_PERSON, "reports_to", P + "ingrid-solberg", "current", None),
]


def index_part(root, key):
    """The index part that should list a key, if the type's index is split into parts."""
    folder, name = key.split("/", 1)
    path = os.path.join(root, folder, "_index.md")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        parts = re.findall(r"^- `(%s/_index-\d+\.md)` (\S+)" % re.escape(folder), fh.read(), re.M)
    before = [f for f, first in parts if first <= name]
    return (before[-1] if before else parts[0][0]) if parts else None


def main(root, new_person=False):
    store = graphmd.Store(root)
    mirrored = any(f.kind == "edge" and f.arrow == "<-" for n in store.nodes.values() for f in n.facts)
    problems = store.check(mirrored)
    facts = {}
    for src, rel, dst, f in store.edges():
        facts.setdefault((src, rel, dst), []).append(f)

    expected = EXPECTED + (NEW_PERSON_FACTS if new_person else [])
    score = 0
    print("Expected changes (%s store)" % ("mirrored" if mirrored else "write-once"))
    for label, src, rel, dst, state, dates in expected:
        src, dst = key(src), key(dst)
        found = facts.get((src, rel, dst), [])
        ok = [f for f in found if state_of(f) == state]
        note = ""
        if ok and dates:
            date_key = "until" if state == "ended" else "from"
            got = {str(f.details.get(date_key)) for f in ok}
            if not got & dates:
                note = " (date %s, expected one of %s)" % (", ".join(sorted(got)), ", ".join(sorted(dates)))
        mirror = ""
        if mirrored and ok and dst in store.nodes:
            back = [g for g in store.nodes[dst].facts
                    if g.kind == "edge" and g.arrow == "<-" and g.rel == rel and g.target == src]
            if not back:
                mirror = " MISSING MIRROR"
            elif not any(state_of(g) == state for g in back):
                mirror = " MIRROR NOT UPDATED"
        passed = bool(ok) and not note and not mirror
        score += passed
        print("  %s %-34s %s%s%s" % ("ok  " if passed else "FAIL", label,
                                     "found" if ok else "not found (%s)" % (", ".join(state_of(f) for f in found) or "absent"),
                                     note, mirror))

    print("\nNew things")
    for nid in NEW_THINGS:
        node = store.nodes.get(nid)
        print("  %s %s%s" % ("ok  " if node else "FAIL", nid, "" if nid in store.index else " (not in index)"))
        score += bool(node) and nid in store.index
    for nid, prop, value in NEW_PROPS:
        node = store.nodes.get(nid)
        has = bool(node) and value in node.props(prop)
        print("  %s %s %s: %s" % ("ok  " if has else "FAIL", nid, prop, value))
        score += has

    # Anything else that changed: facts in the world that disappeared or changed state.
    touched = {(key(e[1]), e[2], key(e[3])) for e in EXPECTED}
    lost = []
    for src, rel, dst, frm, until in E:
        src, dst = key(src), key(dst)
        if (src, rel, dst) in touched:
            continue
        found = facts.get((src, rel, dst), [])
        want = "ended" if until else "current"
        if not any(state_of(f) == want for f in found):
            lost.append("%s %s %s" % (src, rel, dst))
    print("\nUnrelated facts lost or changed: %d%s" % (len(lost), "".join("\n  " + x for x in lost[:10])))

    errors = [p for p in problems if p[0] == "error"]
    print("Checker: %d errors, %d warnings" % (len(errors), len(problems) - len(errors)))
    for level, where, line_no, msg in problems[:15]:
        print("  %s %s:%s %s" % (level, where, line_no, msg))
    total = len(expected) + len(NEW_THINGS) + len(NEW_PROPS)
    if new_person:
        others = sorted(k for k, n in store.nodes.items() if (n.title or "").lower().startswith(("lucía", "lucia")))
        where = store.index.get(NEW_PERSON, (None,))[0]
        want = index_part(root, NEW_PERSON) or "README.md"
        checks = [("5c key is %s" % NEW_PERSON, NEW_PERSON in store.nodes, ", ".join(others) or "no file"),
                  ("5d role is data engineer", NEW_PERSON in store.nodes and "data engineer" in store.nodes[NEW_PERSON].props("role"), ""),
                  ("5e indexed in %s" % want, where == want, "indexed in %s" % where)]
        print("\nNew person")
        for label, ok, note in checks:
            print("  %s %s%s" % ("ok  " if ok else "FAIL", label, "" if ok else " (%s)" % note))
            score += ok
        total += len(checks)
    print("\nScore: %d / %d expected changes; %d checker errors; %d unrelated facts changed" % (score, total, len(errors), len(lost)))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--new-person"]
    if len(args) != 1:
        print(__doc__.strip())
        sys.exit(2)
    main(args[0], "--new-person" in sys.argv)
