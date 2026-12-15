#!/usr/bin/env python3
"""Grow the test world with unrelated filler, to test how read cost grows.

  python3 tests/scale.py <factor> <out-dir> [format ...]

Adds (factor - 1) copies of a filler "division" to the world: teams, people,
services, incidents and customers that link only to each other. The answers to
every test question stay the same, so any change in read cost comes from size.
Large graphmd indexes are split into one file per type (see docs/spec.md).
"""

import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world  # noqa: E402
from world import E, N  # noqa: E402

FIRST = ["Ada", "Bruno", "Carmen", "Dmitri", "Elif", "Farah", "Goran", "Hana", "Ivo", "Jun", "Kofi", "Lena",
         "Mateo", "Nora", "Oskar", "Pia", "Quentin", "Rosa", "Stefan", "Tara", "Umar", "Vera", "Wim", "Xena",
         "Yara", "Zane"]
LAST = ["Abbott", "Banerjee", "Castro", "Dubois", "Eriksen", "Fontaine", "Gallo", "Horvat", "Ibarra", "Jansen",
        "Kaur", "Lindqvist", "Moreau", "Novak", "Oyelaran", "Petrov", "Quinn", "Rahman", "Silva", "Takeda",
        "Ueda", "Varga", "Weiss", "Yilmaz", "Zielinski"]
WORDS = ["atlas", "beacon", "cobalt", "delta", "ember", "falcon", "garnet", "harbor", "indigo", "juniper",
         "kestrel", "lumen", "meridian", "nimbus", "onyx", "pylon", "quartz", "raven", "sierra", "tundra"]


def grow(factor, seed=7):
    rnd = random.Random(seed)
    used = set(N)
    for d in range(1, factor):
        tag = "d%02d" % d
        teams = []
        for t in range(3):
            tid = "teams/%s-%s" % (rnd.choice(WORDS), tag)
            while tid in used:
                tid = "teams/%s-%s" % (rnd.choice(WORDS), tag)
            used.add(tid)
            world.node(tid, tid.split("/")[1].replace("-", " ").title() + " team", "Filler team in division %s." % tag)
            teams.append(tid)
        people = []
        for p in range(18):
            name = "%s %s" % (rnd.choice(FIRST), rnd.choice(LAST))
            pid = "people/%s-%s" % (name.lower().replace(" ", "-"), tag)
            if pid in used:
                continue
            used.add(pid)
            world.node(pid, "%s (%s)" % (name, tag), "Engineer in division %s." % tag,
                       props=[("role", "software engineer"), ("location", rnd.choice(["Remote", "Lisbon", "Austin"]))])
            people.append(pid)
            world.rel(pid, "member_of", rnd.choice(teams), "2023-0%d-01" % rnd.randint(1, 9))
        mgr = people[0]
        for pid in people[1:]:
            world.rel(pid, "reports_to", mgr, "2023-01-01")
        services = []
        for s in range(8):
            sid = "services/%s-%s-%d" % (rnd.choice(WORDS), tag, s)
            used.add(sid)
            world.node(sid, sid.split("/")[1].replace("-", " "), "Filler service in division %s." % tag,
                       props=[("language", rnd.choice(["Go", "Python", "Kotlin"])), ("customer_facing", rnd.choice(["yes", "no"]))])
            world.rel(sid, "owned_by", rnd.choice(teams))
            for dep in rnd.sample(services, min(len(services), 2)):
                world.rel(sid, "depends_on", dep)
            services.append(sid)
        for i in range(3):
            iid = "incidents/inc-%s-%03d" % (tag, i)
            used.add(iid)
            world.node(iid, iid.split("/")[1].upper(), "Filler incident.", props=[("date", "2025-0%d-1%d" % (i + 1, i)),
                                                                                  ("severity", rnd.choice(["sev1", "sev2", "sev3"]))])
            world.rel(iid, "affected", rnd.choice(services))
            world.rel(iid, "commanded_by", rnd.choice(people))
            for r in rnd.sample(people, 2):
                world.rel(r, "responded_to", iid)
        for c in range(2):
            cid = "customers/%s-%s-co-%d" % (rnd.choice(WORDS), tag, c)
            used.add(cid)
            world.node(cid, cid.split("/")[1].replace("-", " ").title(), "Filler customer.", props=[("tier", "bronze")])
            world.rel(cid, "uses", rnd.choice(services))
            world.rel(cid, "managed_by", rnd.choice(people))
    return len(N), len(E)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__.strip())
        sys.exit(2)
    factor, out = int(sys.argv[1]), sys.argv[2]
    print("things: %d, relationships: %d" % grow(factor))
    import build
    build.SPLIT_INDEX = True
    build.SHUFFLE_JSONL = True
    formats = [a for a in sys.argv[3:] if not a.startswith("--")] or build.FORMATS
    paths = build.build(out, formats)
    for fmt, path in paths.items():
        print("%-6s %s" % (fmt, path))
    if "--cost" in sys.argv:  # the read-cost model of tests/static.py, at this size
        from static import read_cost
        rows, _ = read_cost(paths)
        print("\nRead cost with basic tools: tokens of stored data read, index files included")
        print("  q    " + "".join("%9s" % f for f in paths))
        for row in rows:
            print("  %-4s " % row["id"] + "".join("%9d" % row[f] for f in paths))
        print("  med  " + "".join("%9d" % sorted(r[f] for r in rows)[len(rows) // 2] for f in paths))
