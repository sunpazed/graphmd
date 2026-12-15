#!/usr/bin/env python3
"""Tests for tools/graphmd.py: the checker finds damage, and fix repairs it.

  python3 tests/test_tool.py
"""

import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import graphmd  # noqa: E402
import build  # noqa: E402
from build import write_gm  # noqa: E402


def edges(root):
    return sorted((s, r, d, f.ended, tuple(sorted(f.details.items()))) for s, r, d, f in graphmd.Store(root).edges())


def errors(root):
    return [p for p in graphmd.Store(root).check() if p[0] == "error"]


def edit(path, fn):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(fn(text))


def main():
    tmp = tempfile.mkdtemp(prefix="graphmd-test-")
    split = build.SPLIT_INDEX, build.SPLIT_AT
    try:
        root = os.path.join(tmp, "store")
        write_gm(root, True)
        original = edges(root)
        assert errors(root) == [], "a generated store should have no errors"

        # 1. Remove every <- line from three files: the checker reports each one, fix restores them.
        removed = 0
        for f in ["teams/payments.md", "services/auth-service.md", "people/alice-chen.md"]:
            path = os.path.join(root, f)
            with open(path, encoding="utf-8") as fh:
                removed += sum(1 for l in fh if " <- [[" in l)
            edit(path, lambda t: "\n".join(l for l in t.split("\n") if " <- [[" not in l))
        missing = [p for p in errors(root) if "missing mirror" in p[3]]
        assert len(missing) == removed, (len(missing), removed)
        changes = graphmd.Store(root).fix()
        assert len(changes) == removed, (len(changes), removed)
        assert errors(root) == [], errors(root)
        assert edges(root) == original, "fix must restore the same graph"
        print("ok  removed %d mirror lines; checker found %d; fix restored all" % (removed, len(missing)))

        # 2. A mirror line whose dates differ from its partner.
        path = os.path.join(root, "teams/payments.md")
        edit(path, lambda t: t.replace("member_of <- [[people/ben-okafor]] (from 2022-01-10)",
                                       "member_of <- [[people/ben-okafor]] (from 2022-02-10)"))
        found = [p for p in errors(root) if "differs from its mirror" in p[3]]
        assert len(found) == 1, found
        print("ok  mirror with different dates reported")
        edit(path, lambda t: t.replace("(from 2022-02-10)", "(from 2022-01-10)"))

        # 3. A link to a file that does not exist.
        path = os.path.join(root, "people/ben-okafor.md")
        edit(path, lambda t: t.replace("- role: senior engineer", "- role: senior engineer\n- works_on -> [[projects/nope]]"))
        found = [p for p in errors(root) if "has no file" in p[3]]
        assert len(found) == 1, found
        print("ok  broken link reported")
        edit(path, lambda t: t.replace("\n- works_on -> [[projects/nope]]", ""))

        # 4. A struck-out fact with no until date, and a bad date.
        edit(path, lambda t: re.sub(r"- member_of -> \[\[teams/payments\]\] \(from 2022-01-10\)",
                                    "- ~~member_of -> [[teams/payments]]~~ (from 2022-01-1x)", t))
        probs = graphmd.Store(root).check()
        assert any("not a date" in p[3] for p in probs), probs
        assert any("no 'until' date" in p[3] for p in probs), probs
        print("ok  bad date and struck-out fact without until reported")

        # 5. A relationship between the wrong types of thing (member_of must point to a team).
        root3 = os.path.join(tmp, "store3")
        write_gm(root3, True)
        edit(os.path.join(root3, "people/ben-okafor.md"),
             lambda t: t.replace("- role: senior engineer", "- role: senior engineer\n- member_of -> [[services/auth-service]]"))
        probs = graphmd.Store(root3).check()
        assert any("'member_of' should point to teams, not services" in p[3] for p in probs), probs
        print("ok  relationship to the wrong type of thing reported")

        # 6. A new thing missing from the index: warned, and fix adds it.
        root2 = os.path.join(tmp, "store2")
        write_gm(root2, True)
        with open(os.path.join(root2, "services/new-thing.md"), "w", encoding="utf-8") as fh:
            fh.write("# New thing\nA test.\n\n- depends_on -> [[services/auth-service]]\n")
        probs = graphmd.Store(root2).check()
        assert any("not listed in the index" in p[3] for p in probs), probs
        graphmd.Store(root2).fix()
        assert errors(root2) == [], errors(root2)
        assert "services/new-thing" in graphmd.Store(root2).index
        assert "- [[services/new-thing]] New thing — A test." in under(os.path.join(root2, "README.md"), "### services")
        print("ok  unindexed thing reported; fix added the mirror and the index line under its type")

        # 7. A new store made from the seed, where only the -> lines were written.
        root4 = os.path.join(tmp, "store4")
        os.makedirs(os.path.join(root4, "people"))
        os.makedirs(os.path.join(root4, "teams"))
        shutil.copy(os.path.join(HERE, "..", "seed", "README.md"), root4)
        assert errors(root4) == [], "the seed on its own should have no errors"
        with open(os.path.join(root4, "people/ada-park.md"), "w", encoding="utf-8") as fh:
            fh.write("# Ada Park\nDesigner.\n\n- aka: Ada\n- member_of -> [[teams/design]] (from 2023-06-01)\n")
        with open(os.path.join(root4, "teams/design.md"), "w", encoding="utf-8") as fh:
            fh.write("# Design\nThe design team.\n")
        assert [p for p in errors(root4) if "missing mirror" in p[3]], "a store with no <- lines must still be checked"
        assert [p for p in graphmd.Store(root4).check(mirrored=False) if p[0] == "error"] == []
        graphmd.Store(root4).fix()
        assert errors(root4) == [], errors(root4)
        readme = os.path.join(root4, "README.md")
        assert under(readme, "### people") == ["- [[people/ada-park]] Ada Park (aka Ada) — Designer."], under(readme, "### people")
        assert under(readme, "### teams") == ["- [[teams/design]] Design — The design team."], under(readme, "### teams")
        print("ok  store with only -> lines reported; fix added the <- line and an index heading per type")

        # 8. Stores whose index is split into one file per type, and per letter.
        build.SPLIT_INDEX, build.SPLIT_AT = True, 10   # 29 people: split by letter; 7 teams: one file
        root5 = os.path.join(tmp, "store5")
        write_gm(root5, True)
        new = {"people/zoe-new": "# Zoe New\nTester.\n\n- aka: Zed\n",
               "people/anna-new": "# Anna New\nTester.\n",
               "teams/new-team": "# New team\nA test.\n",
               "sites/hq": "# HQ\nHead office.\n"}
        os.makedirs(os.path.join(root5, "sites"))
        for nid, text in new.items():
            with open(os.path.join(root5, nid + ".md"), "w", encoding="utf-8") as fh:
                fh.write(text)
        graphmd.Store(root5).fix()
        store = graphmd.Store(root5)
        assert errors(root5) == [], errors(root5)
        where = {nid: store.index[nid][0] for nid in new}
        assert where == {"people/zoe-new": "people/index-z.md", "people/anna-new": "people/index-a.md",
                         "teams/new-team": "teams/index.md", "sites/hq": "sites/index.md"}, where
        a_lines = [l for l in read(os.path.join(root5, "people/index-a.md")) if l.startswith("- [[")]
        assert a_lines == sorted(a_lines), "index lines must stay in order"
        assert any(l.startswith("- `people/index-z.md`") for l in under(os.path.join(root5, "people/index.md"), "## Files"))
        assert "- Zed: [[people/zoe-new]] Zoe New" in under(os.path.join(root5, "people/index.md"), "## Other names")
        assert under(os.path.join(root5, "README.md"), "## Index")[-1].startswith("- `sites/index.md`"), \
            "the README lists types in their own order, so a new type goes at the end"
        print("ok  fix added index lines to the right file when the index is split by type and by letter")
    finally:
        build.SPLIT_INDEX, build.SPLIT_AT = split
        shutil.rmtree(tmp)
    print("all tool tests passed")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read().split("\n")


def under(path, heading):
    """The non-blank lines under a heading, up to the next heading of the same or a higher level."""
    lines = read(path)
    start = lines.index(heading) + 1
    level = heading.split(" ")[0]
    end = next((i for i in range(start, len(lines))
                if lines[i].startswith("#") and len(lines[i].split(" ")[0]) <= len(level)), len(lines))
    return [l for l in lines[start:end] if l.strip()]


if __name__ == "__main__":
    main()
