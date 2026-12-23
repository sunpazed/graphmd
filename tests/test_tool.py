#!/usr/bin/env python3
"""Tests for tools/graphmd.py: the checker finds damage, and fix repairs it.

  python3 tests/test_tool.py
"""

import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import graphmd  # noqa: E402
import build  # noqa: E402
from build import write_gm  # noqa: E402
from world import E as world_E_list, N  # noqa: E402


def world_E():
    return world_E_list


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
        edit(path, lambda t: t.replace("member_of <- [[people/ben-okafor]] (2022-01-10/..)",
                                       "member_of <- [[people/ben-okafor]] (2022-02-10/..)"))
        found = [p for p in errors(root) if "differs from its mirror" in p[3]]
        assert len(found) == 1, found
        print("ok  mirror with different dates reported")
        edit(path, lambda t: t.replace("(2022-02-10/..)", "(2022-01-10/..)"))

        # 3. A link to a file that does not exist.
        path = os.path.join(root, "people/ben-okafor.md")
        edit(path, lambda t: t.replace("- role: senior engineer", "- role: senior engineer\n- works_on -> [[projects/nope]]"))
        found = [p for p in errors(root) if "has no file" in p[3]]
        assert len(found) == 1, found
        print("ok  broken link reported")
        edit(path, lambda t: t.replace("\n- works_on -> [[projects/nope]]", ""))

        # 4. Bad dates, and the rules on struck-out facts.
        line = "- member_of -> [[teams/payments]] (2022-01-10/..)"
        for bad, message in [("- member_of -> [[teams/payments]] (2022-01-1x/..)", "not a date"),
                             ("- member_of -> [[teams/payments]] (2024-01-10/2022-01-10)", "starts after it ends"),
                             ("- ~~member_of -> [[teams/payments]]~~ (2022-01-10/..)", "cannot have an open end"),
                             ("- member_of -> [[teams/payments]] (! typo)", "marked ! must be struck out"),
                             ("- member_of -> [[teams/payments]] since January", "cannot be read as one"),
                             ("- member_of -> [[teams/payments]] (2022-01-10/2024-01-31)", "end date has passed")]:
            edit(path, lambda t: t.replace(line, bad))
            probs = graphmd.Store(root, today="2026-12-15").check()
            assert any(message in p[3] for p in probs), (message, probs)
            edit(path, lambda t: t.replace(bad, line))
        print("ok  bad dates, start after end, and the rules on struck-out facts reported")

        # 5. A relationship between the wrong types of entity (member_of must point to a team).
        root3 = os.path.join(tmp, "store3")
        write_gm(root3, True)
        edit(os.path.join(root3, "people/ben-okafor.md"),
             lambda t: t.replace("- role: senior engineer", "- role: senior engineer\n- member_of -> [[services/auth-service]]"))
        probs = graphmd.Store(root3).check()
        assert any("'member_of' should point to teams, not services" in p[3] for p in probs), probs
        print("ok  relationship to the wrong type of entity reported")

        # 6. A new entity missing from the index: warned, and fix adds it.
        root2 = os.path.join(tmp, "store2")
        write_gm(root2, True)
        with open(os.path.join(root2, "services/new-entity.md"), "w", encoding="utf-8") as fh:
            fh.write("# New entity\nA test.\n\n- depends_on -> [[services/auth-service]]\n")
        probs = graphmd.Store(root2).check()
        assert any("not listed in the index" in p[3] for p in probs), probs
        graphmd.Store(root2).fix()
        assert errors(root2) == [], errors(root2)
        assert "services/new-entity" in graphmd.Store(root2).index
        assert "- [[services/new-entity]] New entity: A test." in under(os.path.join(root2, "README.md"), "### services")
        print("ok  unindexed entity reported; fix added the mirror and the index line under its type")

        # 7. A new store made from the seed, where only the -> lines were written.
        root4 = os.path.join(tmp, "store4")
        os.makedirs(os.path.join(root4, "people"))
        os.makedirs(os.path.join(root4, "teams"))
        shutil.copy(os.path.join(HERE, "..", "seed", "README.md"), root4)
        assert errors(root4) == [], "the seed on its own should have no errors"
        with open(os.path.join(root4, "people/ada-park.md"), "w", encoding="utf-8") as fh:
            fh.write("# Ada Park\nDesigner.\n\n- aka = Ada\n- member_of -> [[teams/design]] (2023-06-01/..)\n")
        with open(os.path.join(root4, "teams/design.md"), "w", encoding="utf-8") as fh:
            fh.write("# Design\nThe design team.\n")
        assert [p for p in errors(root4) if "missing mirror" in p[3]], "a store with no <- lines must still be checked"
        assert not [p for p in graphmd.Store(root4).check(mirrored=False) if "missing mirror" in p[3]]
        graphmd.Store(root4).fix()
        assert errors(root4) == [], errors(root4)
        readme = os.path.join(root4, "README.md")
        assert under(readme, "### people") == ["- [[people/ada-park]] Ada Park = Ada: Designer."], under(readme, "### people")
        assert under(readme, "### teams") == ["- [[teams/design]] Design: The design team."], under(readme, "### teams")
        print("ok  store with only -> lines reported; fix added the <- line and an index heading per type")

        # 8. Stores whose index is split into one file per type, and into numbered parts.
        build.SPLIT_INDEX, build.SPLIT_AT = True, 10   # 29 people: three parts; 7 teams: one file
        root5 = os.path.join(tmp, "store5")
        write_gm(root5, True)
        new = {"people/zoe-new": "# Zoe New\nTester.\n\n- aka = Zed\n",
               "people/anna-new": "# Anna New\nTester.\n",
               "teams/new-team": "# New team\nA test.\n",
               "sites/hq": "# HQ\nHead office.\n"}
        os.makedirs(os.path.join(root5, "sites"))
        edit(os.path.join(root5, "README.md"), lambda t: t.replace("## Types\n\n", "## Types\n\n- `sites/`: an office.\n"))
        for nid, text in new.items():
            with open(os.path.join(root5, nid + ".md"), "w", encoding="utf-8") as fh:
                fh.write(text)
        graphmd.Store(root5).fix()
        store = graphmd.Store(root5)
        assert errors(root5) == [], errors(root5)
        where = {nid: store.index[nid][0] for nid in new}
        assert where == {"people/zoe-new": "people/_index-3.md", "people/anna-new": "people/_index-1.md",
                         "teams/new-team": "teams/_index.md", "sites/hq": "sites/_index.md"}, where
        part1 = [l for l in read(os.path.join(root5, "people/_index-1.md")) if l.startswith("- [[")]
        assert part1 == sorted(part1), "index lines must stay in order"
        assert "- Zed = [[people/zoe-new]]" in read(os.path.join(root5, "people/_index.md"))
        assert under(os.path.join(root5, "README.md"), "## Index")[-1].startswith("- `sites/_index.md`"), \
            "the README lists types in their own order, so a new type goes at the end"
        print("ok  fix added index lines to the right file when the index is split by type and into parts")

        # 9. Other parts of the format: alternative names without a word, brackets that are not details,
        #    a merged entity, a continuation file, a key that is not in NFC form, and keys that differ in case.
        root6 = os.path.join(tmp, "store6")
        os.makedirs(os.path.join(root6, "people"))
        os.makedirs(os.path.join(root6, "teams"))
        shutil.copy(os.path.join(HERE, "..", "seed", "README.md"), root6)
        files = {
            "people/ada-park.md": "# Ada Park\nDesigner.\n\n- = Ada P\n- role: Designer (Payments)\n- member_of -> [[teams/design]] (2023-06-01/..)\n",
            "people/ada-p.md": "# Ada P\nA duplicate of Ada Park.\n\n- same_as = [[people/ada-park]]\n",
            "teams/design.md": "# Design\nThe design team.\n\n- [[teams/design.member_of]]\n",
            "teams/design.member_of.md": "# Design: members\n\n- member_of <- [[people/ada-park]] (2023-06-01/..)\n",
        }
        for name, text in files.items():
            with open(os.path.join(root6, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        graphmd.Store(root6).fix()
        store = graphmd.Store(root6)
        assert errors(root6) == [], errors(root6)
        ada = store.nodes["people/ada-park"]
        assert ada.other_names() == ["Ada P"] and ada.props("role") == ["Designer (Payments)"], ada.facts
        assert store.nodes["people/ada-p"].merged_into() == "people/ada-park" and "people/ada-p" not in store.index
        assert store.into("teams/design", "member_of") and "teams/design.member_of" not in store.nodes
        decomposed = unicodedata.normalize("NFD", "people/tomás.md")
        with open(os.path.join(root6, decomposed), "w", encoding="utf-8") as fh:
            fh.write("# Tomás\nA test.\n")
        with open(os.path.join(root6, "people/Ada-Park.md"), "w", encoding="utf-8") as fh:
            fh.write("# Ada Park\nA second file.\n")
        probs = graphmd.Store(root6).check()
        on_disk = set(os.listdir(os.path.join(root6, "people")))
        if decomposed.split("/")[1] in on_disk:   # some file systems store names in composed form whatever is written
            assert any("not in Unicode composed form" in p[3] for p in probs), probs
        if {"Ada-Park.md", "ada-park.md"} <= on_disk:  # file systems that ignore case keep only one of the two
            assert any("differ only in case" in p[3] for p in probs), probs
        print("ok  alternative names, brackets that are not details, merged entities, continuation files and key forms")

        # 10. A fact that was never true, written as the agents in the key test wrote it.
        node = graphmd.Node("people/søren-lund", "people/søren-lund.md")
        for line in ["- ~~works_on -> [[projects/atlas]]~~ (2024-01-01/.. ! recorded by mistake, never there)",
                     "- ~~works_on -> [[projects/atlas]]~~ (2024-01-01/.., ! recorded by mistake, never there)"]:
            f = graphmd.Fact(node, 1, line)
            assert f.kind == "edge" and f.wrong and f.ended, line
            assert f.details["!"] == "recorded by mistake, never there" and f.details.get("open"), f.details
        store = graphmd.Store(root6)
        store.problems = []
        store.nodes["people/ada-park"].facts = [graphmd.Fact(store.nodes["people/ada-park"], 9,
                                                "- ~~member_of -> [[teams/design]]~~ (2023-06-01/.. ! typo)")]
        assert not any("open end" in p[3] for p in store.check()), store.problems
        print("ok  a fact marked ! keeps its dates, with or without a comma before the !")

        # 11. Brackets after a relationship's link, as the agents in the seeding test wrote them.
        for line, ended, want in [
                ("- works_at -> [[orgs/forno-azul]] (role: baker) (2025-04-01/..)", False, "2025-04-01/.., role: baker"),
                ("- friend_of -> [[people/duarte-nunes]] (best friend from university)", False, "best friend from university"),
                ("- works_at -> [[orgs/tidewater]] (role: data analyst, remote)", False, "role: data analyst, remote"),
                ("- ~~lives_in -> [[places/lisbon]] (/)~~", True, "/"),
                ("- attends -> [[events/christmas]] (2026-12-24/)", False, "2026-12-24/")]:
            f = graphmd.Fact(node, 1, line)
            assert f.kind == "edge" and f.ended == ended and graphmd.render_details(f.details) == want, \
                (line, f.kind, graphmd.render_details(f.details))
        f = graphmd.Fact(node, 1, "- title: Engineer (Payments)")
        assert f.kind == "prop" and f.value == "Engineer (Payments)" and not f.details, f.value
        store = graphmd.Store(root6)
        store.problems = []
        store.nodes["people/ada-park"].facts = [graphmd.Fact(store.nodes["people/ada-park"], 9,
                                                "- member_of -> [[teams/design]] (2023-06-01/)")]
        assert not any("unknown end" in p[3] for p in store.check()), store.problems
        print("ok  brackets after a link: words, several groups, strike-out round the brackets, an unknown end")

        # 12. Keys used in details are declared on their own line; `!` may stand alone, with commas in its reason.
        store = graphmd.Store(root6)
        assert "told" in store.detail_keys and "role" in store.detail_keys and "told:" not in store.rels, store.rels
        f = graphmd.Fact(node, 1, "- ~~born: 2021~~ (! wrong year, it was 2020)")
        assert f.kind == "prop" and f.value == "2021" and f.wrong and f.details["!"] == "wrong year, it was 2020", f.details
        f = graphmd.Fact(node, 1, "- lives_in -> [[places/porto]] (2025-03/.., told: Marco 2026-11-02)")
        assert f.details["told"] == "Marco 2026-11-02" and f.details["from"] == "2025-03", f.details
        print("ok  keys declared for details, a ! alone in its brackets, and where a fact came from")

        # 14. A relationship that reads the same both ways is written with <-> in both files.
        root7 = os.path.join(tmp, "both-ways")
        for folder in ("people", "teams"):
            os.makedirs(os.path.join(root7, folder))
        files = {
            "README.md": open(os.path.join(HERE, "..", "seed", "README.md"), encoding="utf-8").read()
            + "\n### people\n\n- [[people/ada-park]] Ada Park: designer.\n- [[people/inês-silva]] Inês Silva: engineer.\n"
            + "\n### teams\n\n- [[teams/design]] Design: the design team.\n",
            "people/ada-park.md": "# Ada Park\nDesigner.\n\n- works_with <-> [[people/inês-silva]] (2024-10-01/..)\n"
                                  "- member_of -> [[teams/design]]\n",
            "people/inês-silva.md": "# Inês Silva\nEngineer.\n\n- works_with <-> [[people/ada-park]] (2024-10-01/..)\n",
            "teams/design.md": "# Design\nThe design team.\n\n- member_of <- [[people/ada-park]]\n"}
        for name, text in files.items():
            with open(os.path.join(root7, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        ada, ines, design = (os.path.join(root7, f) for f in ("people/ada-park.md", "people/inês-silva.md", "teams/design.md"))
        store = graphmd.Store(root7)
        assert store.symmetric == {"works_with"} and not store.check(), (store.symmetric, store.problems)
        assert [(r, d) for r, d, f in store.out("people/ada-park", "works_with")] == [("works_with", "people/inês-silva")]
        assert [(r, d) for r, d, f in store.out("people/inês-silva", "works_with")] == [("works_with", "people/ada-park")]
        # A missing <-> line is found, and fix adds it with the same details.
        edit(ines, lambda t: t.replace("- works_with <-> [[people/ada-park]] (2024-10-01/..)\n", ""))
        assert any("'- works_with <-> [[people/ada-park]]'" in p[3] for p in errors(root7)), errors(root7)
        assert graphmd.Store(root7).fix() == ["people/inês-silva.md: - works_with <-> [[people/ada-park]] (2024-10-01/..)"]
        assert not errors(root7), errors(root7)
        # The two lines must have the same details.
        edit(ines, lambda t: t.replace("(2024-10-01/..)", "(2024-11-01/..)"))
        assert any("differs from its mirror" in p[3] for p in errors(root7)), errors(root7)
        edit(ines, lambda t: t.replace("(2024-11-01/..)", "(2024-10-01/..)"))
        # Written with -> and <- although the README declares <->: readable, but a warning.
        edit(ada, lambda t: t.replace("works_with <->", "works_with ->"))
        edit(ines, lambda t: t.replace("works_with <->", "works_with <-"))
        probs = graphmd.Store(root7).check()
        assert not [p for p in probs if p[0] == "error"] and \
            sum("reads the same both ways" in p[3] for p in probs) == 2, probs
        edit(ada, lambda t: t.replace("works_with ->", "works_with <->"))
        edit(ines, lambda t: t.replace("works_with <-", "works_with <->"))
        # Written with <-> although the README declares ->: a warning.
        edit(ada, lambda t: t.replace("member_of -> [[teams/design]]", "member_of <-> [[teams/design]]"))
        edit(design, lambda t: t.replace("member_of <- [[people/ada-park]]", "member_of <-> [[people/ada-park]]"))
        probs = graphmd.Store(root7).check()
        assert not [p for p in probs if p[0] == "error"] and any("declares it with ->" in p[3] for p in probs), probs
        # A <-> line still joins only the types its declaration gives.
        edit(ada, lambda t: t + "- works_with <-> [[teams/design]]\n")
        edit(design, lambda t: t + "- works_with <-> [[people/ada-park]]\n")
        assert any("'works_with' joins" in p[3] for p in errors(root7)), errors(root7)
        print("ok  relationships that read the same both ways, written with <-> in both files")

        # 15. Index files start with _, so entities may be called Index; a continuation file has a # line;
        #     a fact with one date is not struck out later; an index line can hold several alternative names.
        root8 = os.path.join(tmp, "index-names")
        for folder in ("people", "teams"):
            os.makedirs(os.path.join(root8, folder))
        files = {
            "README.md": open(os.path.join(HERE, "..", "seed", "README.md"), encoding="utf-8").read()
            + "\n- `people/_index.md`\n- `teams/_index.md`\n",
            "people/_index.md": "# People\n\n- [[people/ada-park]] Ada Park: designer.\n"
                                "- [[people/index]] Index = Indy = I. Ndex: a person called Index.\n"
                                "- [[people/index-2]] Index 2: a second person.\n",
            "teams/_index.md": "# Teams\n\n- [[teams/design]] Design: the design team.\n",
            "people/ada-park.md": "# Ada Park\nDesigner.\n\n- member_of -> [[teams/design]] (2020-01-01)\n",
            "people/index.md": "# Index\nA person called Index.\n\n- = Indy\n- = I. Ndex\n",
            "people/index-2.md": "# Index 2\nA second person.\n",
            "teams/design.md": "# Design\nThe design team.\n\n- [[teams/design.member_of]]\n",
            "teams/design.member_of.md": "- member_of <- [[people/ada-park]] (2020-01-01)\n"}
        for name, text in files.items():
            with open(os.path.join(root8, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        store = graphmd.Store(root8, today="2026-12-16")
        assert {"people/index", "people/index-2"} <= set(store.nodes), sorted(store.nodes)
        probs = store.check()
        assert [p[3] for p in probs] == ["continuation file does not start with a '# ' line"], probs
        edit(os.path.join(root8, "teams/design.member_of.md"),
             lambda t: "# Design\nMore member_of lines for [[teams/design]].\n\n" + t)
        assert not graphmd.Store(root8, today="2026-12-16").check(), "a fact with one date stays as it is"
        edit(os.path.join(root8, "people/_index.md"), lambda t: re.sub(r"- \[\[people/index\]\].*\n", "", t))
        assert graphmd.Store(root8).fix() == \
            ["people/_index.md: - [[people/index]] Index = Indy = I. Ndex: A person called Index."]
        # An index file named as before 0.7 still reads, with a warning.
        os.rename(os.path.join(root8, "teams/_index.md"), os.path.join(root8, "teams/index.md"))
        edit(os.path.join(root8, "README.md"), lambda t: t.replace("`teams/_index.md`", "`teams/index.md`"))
        probs = graphmd.Store(root8, today="2026-12-16").check()
        assert [p[3] for p in probs] == ["since graphmd 0.7 index files start with _: rename it to _index.md"], probs
        assert build.make_key("snake_case tool") == "snake-case-tool" and build.make_key("_index") == "index"
        print("ok  index files start with _, continuation files, one-date facts and several alternative names")

        # 16. Every store in examples/ passes the checker with no errors.
        examples = os.path.join(HERE, "..", "examples")
        stores = sorted(d for d in os.listdir(examples) if os.path.isdir(os.path.join(examples, d)))
        for name in stores:
            assert not errors(os.path.join(examples, name)), (name, errors(os.path.join(examples, name)))
        print("ok  the example stores pass the checker: %s" % ", ".join(stores))

        # 17. Several folders inside one pair of backticks: read leniently, with a warning.
        root9 = os.path.join(tmp, "joined-folders")
        for folder in ("people", "teams"):
            os.makedirs(os.path.join(root9, folder))
        readme = open(os.path.join(HERE, "..", "seed", "README.md"), encoding="utf-8").read()
        declared = "- `works_with` `people/` <-> `people/`: works with."
        assert declared in readme
        files = {
            "README.md": readme.replace(declared, "- `works_with` `people/ teams/` <-> `people/ teams/`: works with.")
            + "\n### people\n\n- [[people/ada-park]] Ada Park: designer.\n\n### teams\n\n- [[teams/design]] Design: a team.\n",
            "people/ada-park.md": "# Ada Park\nDesigner.\n\n- works_with <-> [[teams/design]]\n",
            "teams/design.md": "# Design\nA team.\n\n- works_with <-> [[people/ada-park]]\n"}
        for name, text in files.items():
            with open(os.path.join(root9, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        store = graphmd.Store(root9)
        assert store.rel_ends["works_with"] == ({"people", "teams"}, {"people", "teams"}), store.rel_ends
        probs = store.check()
        assert not [p for p in probs if p[0] == "error"] and any("own backticks" in p[3] for p in probs), probs
        print("ok  several folders in one pair of backticks are read, with a warning")

        # 18. A detail value in double quotes may contain ", " and "!"; a shared alternative name is a note.
        node = graphmd.Node("meetings/x", "meetings/x.md")
        f = graphmd.Fact(node, 1, '- mentions -> [[organisations/example]] (at: summary:61, quote: "we use it, mostly for alerts", by: haiku)')
        assert f.kind == "edge" and f.details["quote"] == '"we use it, mostly for alerts"' and f.details["by"] == "haiku", f.details
        assert graphmd.render_details(f.details) == 'at: summary:61, quote: "we use it, mostly for alerts", by: haiku'
        f = graphmd.Fact(node, 1, '- status: fixed (2026-07-23/.., scope: "first release, not the hotfix !")')
        assert f.kind == "prop" and f.value == "fixed" and not f.wrong and f.details["scope"].endswith('hotfix !"'), f.details
        f = graphmd.Fact(node, 1, '- ~~born: 2021~~ (note: "from a form", ! wrong year, it was 2020)')
        assert f.wrong and f.details["!"] == "wrong year, it was 2020" and f.details["note"] == '"from a form"', f.details
        root10 = os.path.join(tmp, "shared-names")
        os.makedirs(os.path.join(root10, "people"))
        files = {
            "README.md": open(os.path.join(HERE, "..", "seed", "README.md"), encoding="utf-8").read()
            + "\n### people\n\n- [[people/sam-lee]] Sam Lee = Sam: designer.\n- [[people/sam-patel]] Sam Patel = Sam: engineer.\n",
            "people/sam-lee.md": "# Sam Lee\nDesigner.\n\n- aka = Sam\n",
            "people/sam-patel.md": "# Sam Patel\nEngineer.\n\n- aka = Sam\n"}
        for name, text in files.items():
            with open(os.path.join(root10, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        probs = graphmd.Store(root10).check()
        assert [p[0] for p in probs] == ["note"] and "alternative name 'sam'" in probs[0][3], probs
        print("ok  quoted detail values with commas and !, and a shared alternative name reported as a note")

        # 19. query --during: a period in the spec's notation, four modes, and matches that are only possible.
        root12 = os.path.join(tmp, "during")
        shutil.copytree(os.path.join(HERE, "..", "examples", "company-memory"), root12)
        st = lambda: graphmd.Store(root12, today="2026-12-22")  # noqa: E731
        q = lambda **kw: [n.id for n, _ in st().query(**kw)]   # noqa: E731
        payments, platform = dict(rel="member_of", to="teams/payments"), dict(rel="member_of", to="teams/platform")
        assert q(during="2024", **payments) == ["people/alice-chen", "people/sam-patel"]
        assert q(during="2024", mode="throughout", **payments) == ["people/alice-chen"]
        assert q(rel="member_of", during="2024", mode="ended") == ["people/sam-patel"]
        assert q(rel="member_of", during="2024", mode="started") == ["people/sam-patel"]
        assert q(rel="member_of", during="2027-01", mode="started") == ["people/alice-chen"]
        assert q(on="2024-03", **platform) == ["people/tomás-herrera"]             # a month is the whole month
        assert q(on="2024-09", **payments) == ["people/alice-chen", "people/sam-patel"]  # Sam left on its last day
        assert q(during="2027-02/..", **platform) == ["people/alice-chen", "people/sam-patel", "people/tomás-herrera"]
        assert q(during="/2018-12-31", **payments) == ["people/tomás-herrera"]   # true on his last day there
        store = st()   # his start there is not known, so earlier in 2018 he only possibly was a member
        assert store.query(during="2018-06", **payments) == [] and [n.id for n, _ in store.possible] == ["people/tomás-herrera"]
        assert q(rel="reports_to", to="people/alice-chen", during="2025") == []   # marked ! as never true
        for bad, kw in [("2024-13", {}), ("2025/2024", {}), ("2024", {"mode": "started", "on": "2024"})]:
            try:
                st().query(during=bad, **kw) if "on" not in kw else st().query(**dict(kw, during="2024"))
                raise AssertionError("should refuse %s %s" % (bad, kw))
            except graphmd.Refused:
                pass
        try:
            st().query(rel="member_of", mode="ended")
            raise AssertionError("--ended needs a period")
        except graphmd.Refused:
            pass
        # Tomás leaves Platform on a day the store does not know: struck out, with an unknown end.
        for f in ("people/tomás-herrera.md", "teams/platform.member_of.md"):
            edit(os.path.join(root12, f), lambda t: re.sub(r"- (member_of (?:->|<-) \[\[(?:teams/platform|people/tomás-herrera)\]\]) \(2019/\.\.\)",
                                                          r"- ~~\1~~ (2019/)", t))
        assert not errors(root12), errors(root12)
        store = st()
        assert [n.id for n, _ in store.query(**platform)] == ["people/sam-patel"] and store.possible == []  # ended before today
        assert [n.id for n, _ in store.query(during="2023", **platform)] == [] and \
            [n.id for n, _ in store.possible] == ["people/tomás-herrera"]
        assert [n.id for n, _ in store.query(during="2018", **platform)] == [] and store.possible == []    # before it began
        assert q(rel="member_of", during="2025", mode="ended") == [] and \
            [n.id for n, _ in (lambda s: (s.query(rel="member_of", during="2025", mode="ended"), s.possible)[1])(st())] == \
            ["people/tomás-herrera"]
        # On the command line, possible matches go to stderr, so a pipe takes only the certain ones.
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = graphmd.main(["graphmd.py", "query", root12, "--rel", "member_of", "--to", "teams/platform",
                                 "--during", "2023", "--today", "2026-12-22"])
        assert code == 1 and out.getvalue() == "" and "possibly" in err.getvalue() and "people/tomás-herrera" in err.getvalue() \
            and "0 found, 1 possibly" in err.getvalue(), (out.getvalue(), err.getvalue())
        print("ok  query --during: periods, four modes, a planned move, never-true facts, and possible matches on stderr")

        # 13. The seed is the template in SPEC.md, word for word.
        with open(os.path.join(HERE, "..", "SPEC.md"), encoding="utf-8") as fh:
            spec = fh.read()
        template = spec[spec.index("```markdown\n# <") + len("```markdown\n"):]  # the template is the block after "Starting a store"
        template = template[:template.index("\n```")] + "\n"
        assert "".join(read(os.path.join(HERE, "..", "seed", "README.md"))) and \
            open(os.path.join(HERE, "..", "seed", "README.md"), encoding="utf-8").read() == template, \
            "seed/README.md must be the template in SPEC.md"
        print("ok  seed/README.md matches the template in SPEC.md")

        # 14. add, edit and query keep a store valid, in a small store and in one with a split index.
        for label, parts in (("README index", False), ("split index", True)):
            build.SPLIT_INDEX, build.SPLIT_AT = (True, 10) if parts else (False, build.SPLIT_AT)
            root11 = os.path.join(tmp, "change-" + label.split()[0])
            write_gm(root11, True)
            today = "2026-12-15"
            st = lambda: graphmd.Store(root11, today)  # noqa: E731
            before = len(st().nodes)

            key, _, _ = st().add_entity("people", "Priya Nair", "Backend engineer.", ["Priya"], ["role=backend engineer"])
            assert key == "people/priya-nair" and len(st().nodes) == before + 1 and errors(root11) == [], errors(root11)
            for bad in (("people", "Priya", "x"), ("squads", "Red", "x")):  # an alternative name in use; an unknown type
                try:
                    st().add_entity(*bad)
                    raise AssertionError("should refuse %s" % (bad,))
                except graphmd.Refused:
                    pass

            st().add_link("priya-nair", "member_of", "teams/payments", graphmd.make_details("2026-01-12"))
            assert errors(root11) == [], errors(root11)
            assert ("people/priya-nair", "member_of", "teams/payments") in [e[:3] for e in edges(root11)]
            for args in (("teams/payments", "member_of", "priya-nair"),   # wrong direction
                         ("priya-nair", "owned_by", "teams/payments"),    # wrong types
                         ("priya-nair", "no_such", "teams/payments")):    # not declared
                try:
                    st().add_link(*args, {})
                    raise AssertionError("should refuse %s" % (args,))
                except graphmd.Refused:
                    pass
            try:
                st().add_link("priya-nair", "member_of", "teams/payments", graphmd.make_details("2026-01-12"))
                raise AssertionError("should refuse a duplicate")
            except graphmd.Refused:
                pass

            st().end_link("priya-nair", "member_of", "teams/payments", "2026-06-30")
            assert errors(root11) == [], errors(root11)
            line = [f for f in st().node("priya-nair").facts if f.kind == "edge"][0]
            assert line.ended and line.details["range"] == "2026-01-12/2026-06-30", line.text
            assert [n.id for n, _ in st().query(rel="member_of", to="teams/payments", on="2026-03")].count("people/priya-nair") == 1
            assert [n.id for n, _ in st().query(rel="member_of", to="teams/payments", on="2026-09")].count("people/priya-nair") == 0

            st().set_prop("priya-nair", "role", "tech lead", "2026-07-01")
            assert errors(root11) == [], errors(root11)
            assert [n.id for n, _ in st().query(prop="role=tech lead")] == ["people/priya-nair"]
            store = st()   # the first role had no start date, so before its last day it only possibly held
            assert store.query(prop="role=backend engineer", on="2026-02-01") == [] and \
                [n.id for n, _ in store.possible] == ["people/priya-nair"], store.possible
            assert [n.id for n, _ in st().query(prop="role=backend engineer", on="2026-06-30")] == ["people/priya-nair"]
            assert st().query(prop="role=backend engineer") == []

            st().add_link("priya-nair", "works_on", "projects/eta-v2", {})
            st().correct_link("priya-nair", "works_on", "eta-v2", "wrong project")
            assert errors(root11) == [], errors(root11)
            assert "people/priya-nair" not in [n.id for n, _ in st().query(rel="works_on", to="projects/eta-v2", on="2026-12-01")], \
                "a fact marked ! never held"

            st().rename("priya-nair", "Priya Nair-Shah")
            assert errors(root11) == [], errors(root11)
            assert [n.id for n, _ in st().query(name="priya nair")] == ["people/priya-nair"], "the old name still finds it"
            assert st().lookup("Priya") == "people/priya-nair"
            print("ok  add, edit and query on a store with a %s: valid after each change" % label)

        # 15. query follows a relationship through several steps, limits the candidates and takes several keys.
        build.SPLIT_INDEX, build.SPLIT_AT = False, build.SPLIT_AT
        root12 = os.path.join(tmp, "query-more")
        write_gm(root12, True)
        st = graphmd.Store(root12, "2026-12-15")
        ids = lambda **kw: [n.id for n, _ in st.query(**kw)]  # noqa: E731
        every = ["services/billing-api", "services/customer-portal", "services/invoice-worker", "services/ledger-service"]
        assert ids(rel="depends_on", to="datastores/ledger-db", transitive=True) == every
        assert ids(rel="depends_on", to="datastores/ledger-db") == ["services/ledger-service"], "one step by default"
        assert ids(rel="depends_on", to="Ledger database", depth=1) == ["services/ledger-service"]
        assert ids(rel="depends_on", to="datastores/ledger-db", depth=2) == \
            ["services/billing-api", "services/invoice-worker", "services/ledger-service"]
        assert ids(rel="depends_on", to="datastores/ledger-db", transitive=True, prop="customer_facing=yes") == \
            ["services/billing-api", "services/customer-portal"]
        assert ids(within=",".join(every), prop="customer_facing=yes") == ["services/billing-api", "services/customer-portal"]
        assert ids(rel="uses", to="services/billing-api,services/customer-portal") == \
            sorted(set(ids(rel="uses", to="services/billing-api")) | set(ids(rel="uses", to="services/customer-portal")))
        assert ids(rel="depends_on", frm="services/driver-app-backend", transitive=True), "follows dependencies forward"
        assert "datastores/ledger-db" not in ids(rel="depends_on", frm="services/driver-app-backend", transitive=True)
        for bad in (dict(transitive=True), dict(rel="depends_on", transitive=True),
                    dict(rel="depends_on", to="services/api-gateway", frm="services/billing-api", transitive=True),
                    dict(rel="depends_on", to="services/api-gateway", depth=0)):
            try:
                st.query(**bad)
                raise AssertionError("should refuse %s" % (bad,))
            except graphmd.Refused:
                pass
        # A relationship that loops back must end the search, and the start is not its own result.
        graphmd.Store(root12, "2026-12-15").add_link("services/auth-service", "depends_on", "services/api-gateway", {})
        loop = [n.id for n, _ in graphmd.Store(root12, "2026-12-15").query(
            rel="depends_on", to="services/api-gateway", transitive=True)]
        assert "services/auth-service" in loop and "services/api-gateway" not in loop, loop
        print("ok  query follows a relationship through several steps, limits it to a set and takes several keys")

        # 16. query counts relationships and filters on a property of the far end.
        st = graphmd.Store(root12, "2026-12-15")
        top = st.query(folder="teams", count_in="member_of", sort="count", top=3)
        want = sorted(((sum(1 for x, r, d, f, u in world_E() if r == "member_of" and d == t and u is None), t)
                       for t in [n for n in graphmd.Store(root12).nodes if n.startswith("teams/")]), key=lambda kv: (-kv[0], kv[1]))[:3]
        assert [(st.counts[n.id], n.id) for n, _ in top] == want, (top, want)
        assert [n.id for n, _ in st.query(folder="people", count_in="managed_by", min_count=2)] == \
            ["people/hannah-brooks", "people/paulo-mendes", "people/yuki-sato"]
        sev1 = [i for i in N if i.startswith("incidents/") and any(p[0] == "severity" and p[1] == "sev1" for p in N[i]["props"])]
        who = {x for x, r, d, f, u in world_E() if r == "responded_to" and d in sev1 and u is None}
        got = [n.id for n, _ in st.query(folder="people", rel="responded_to", to_prop="severity=sev1")]
        assert got == sorted(build.key(p) for p in who), got
        cmd = {d for x, r, d, f, u in world_E() if r == "commanded_by" and x in sev1 and u is None}
        got = [n.id for n, _ in st.query(folder="people", rel="commanded_by", from_prop="severity=sev1")]
        assert got == sorted(build.key(p) for p in cmd), got
        for bad in (dict(sort="count"), dict(top=3), dict(to_prop="x=1"), dict(count_in="a", count_out="b"),
                    dict(rel="depends_on", to="services/api-gateway", transitive=True, to_prop="x")):
            try:
                st.query(**bad)
                raise AssertionError("should refuse %s" % (bad,))
            except graphmd.Refused:
                pass
        print("ok  query counts relationships, sorts and trims by count, and filters on a property of the far end")

        # 17. Edge cases in the helper: empty keys, several matching lines, date boundaries,
        # flags before the subcommand, and the kept behaviours of query without --rel.
        root13 = os.path.join(tmp, "edge-cases")
        write_gm(root13, True)
        st13 = lambda: graphmd.Store(root13, "2026-12-15")  # noqa: E731
        for bad in (("people", "!!!", "Punctuation only."),):
            try:
                st13().add_entity(*bad)
                raise AssertionError("should refuse %s" % (bad,))
            except graphmd.Refused:
                pass
        try:
            st13().add_entity("people", "Slash Key", "x", key="people/")
            raise AssertionError("should refuse an empty key slug")
        except graphmd.Refused:
            pass
        try:
            st13().add_entity("people", "Bad Prop", "x", props=["a:b=1"])
            raise AssertionError("should refuse a ':' in a property key")
        except graphmd.Refused:
            pass
        for args, kwargs in [
                (("people", "Bad Name\n", "x"), {}),
                (("people", "Bad Summary", "x\n"), {}),
                (("people", "Bad Aka", "x"), {"akas": ["Bad\n"]}),
                (("people", "Bad Prop Key", "x"), {"props": ["a\nb=1"]}),
                (("people", "Bad Prop Value", "x"), {"props": ["a=b\n"]}),
                (("people", "Bad Prop Tab", "x"), {"props": ["a\tb=1"]})]:
            try:
                st13().add_entity(*args, **kwargs)
                raise AssertionError("should refuse %s %s" % (args, kwargs))
            except graphmd.Refused:
                pass
        try:
            graphmd.make_details(text="role: lead\n")
            raise AssertionError("should refuse multiline details")
        except graphmd.Refused:
            pass
        assert graphmd.period("9999-12") == ("9999-12-01", "9999-12-31")
        try:
            graphmd.day_before("0001-01-01")
            raise AssertionError("should refuse a day before the supported calendar")
        except graphmd.Refused:
            pass
        for bad in (dict(top=-1), dict(count_in="member_of", min_count=-1)):
            try:
                st13().query(**bad)
                raise AssertionError("should refuse %s" % (bad,))
            except graphmd.Refused:
                pass
        # Two lines for the same relationship, distinguished by --from.
        st13().add_entity("people", "Test Person", "Edge-case test.", ["TP"], ["role=tester"])
        for prop, value in (("a\nb", "x"), ("role\n", "x"), ("role", "reviewer\n"), ("", "x")):
            try:
                st13().set_prop("test-person", prop, value)
                raise AssertionError("should refuse property %r=%r" % (prop, value))
            except graphmd.Refused:
                pass
        st13().add_link("test-person", "member_of", "teams/payments", graphmd.make_details("2024-01-01"))
        st13().add_link("test-person", "member_of", "teams/payments", graphmd.make_details("2024-02-01"))
        try:
            st13().end_link("test-person", "member_of", "teams/payments", "2026-01-01")
            raise AssertionError("should refuse to end several matching lines")
        except graphmd.Refused:
            pass
        with contextlib.redirect_stdout(io.StringIO()):
            assert graphmd.main(["graphmd.py", "edit", "end", root13, "test-person", "member_of", "teams/payments",
                                 "--from", "2024-02-01", "--until", "2026-01-01"]) == 0
        ended = [f for f in st13().node("test-person").facts if f.kind == "edge" and f.ended]
        assert len(ended) == 1 and ended[0].details["range"] == "2024-02-01/2026-01-01", ended
        try:
            st13().set_prop("test-person", "role", "reviewer", "0001-01-01")
            raise AssertionError("should refuse a start with no day before it")
        except graphmd.Refused:
            pass
        # Global flags before the subcommand.
        with contextlib.redirect_stdout(io.StringIO()):
            assert graphmd.main(["graphmd.py", "--today=2026-01-01", "add", "entity", root13, "people", "Flag Test",
                                 "--summary", "Flags before the subcommand."]) == 0
        assert "people/flag-test" in st13().nodes
        # The spec does not define promoting an existing alternative name; refuse without writing.
        st13().add_entity("people", "Rename Me", "Rename test.", ["RM"])
        path = os.path.join(root13, "people/rename-me.md")
        with open(path, encoding="utf-8") as fh:
            before = fh.read()
        try:
            st13().rename("rename-me", "RM")
            raise AssertionError("should refuse to promote an alternative name")
        except graphmd.Refused:
            pass
        with open(path, encoding="utf-8") as fh:
            assert fh.read() == before
        node = st13().node("rename-me")
        assert node.title == "Rename Me" and node.other_names() == ["RM"], (node.title, node.other_names())
        for bad in ("", "\n", "New Name\n"):
            try:
                st13().rename("rename-me", bad)
                raise AssertionError("should refuse rename to %r" % bad)
            except graphmd.Refused:
                pass
        assert st13().node("rename-me").title == "Rename Me"
        assert errors(root13) == [], errors(root13)
        # Every alternative-name syntax is recognised for that refusal, without editing the file.
        for label, alias, alias_line in (("optional", "ON", "- = ON"), ("translated", "TN", "- 別名 = TN")):
            key = "people/" + label + "-name"
            st13().add_entity("people", label + " Name", "Rename test.", [alias], key=key)
            path = os.path.join(root13, key + ".md")
            edit(path, lambda t: t.replace("- aka = " + alias, alias_line))
            with open(path, encoding="utf-8") as fh:
                before = fh.read()
            try:
                st13().rename(key, alias)
                raise AssertionError("should refuse to promote %s" % alias)
            except graphmd.Refused:
                pass
            with open(path, encoding="utf-8") as fh:
                assert fh.read() == before, label
            node = st13().node(key)
            assert node.title == label + " Name" and node.other_names() == [alias], (label, node.other_names())
        # An ordinary rename retains the old name before free text and leaves free text untouched.
        st13().add_entity("people", "Free Text", "Free text test.", key="people/free-text")
        path = os.path.join(root13, "people/free-text.md")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("\n## Notes\n\n- aka = FT\n")
        st13().rename("free-text", "Free Text Renamed")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        before_notes, notes = text.split("## Notes", 1)
        assert "- aka = Free Text" in before_notes, text
        assert "- aka = FT" in notes, text
        node = st13().node("free-text")
        assert node.title == "Free Text Renamed" and node.other_names() == ["Free Text"], node.other_names()
        # The same refusal applies to an alternative name in a continuation file, without edits.
        st13().add_entity("people", "Continue Me", "Continuation test.", key="people/continue-me")
        main = os.path.join(root13, "people/continue-me.md")
        continuation = os.path.join(root13, "people/continue-me.names.md")
        with open(main, "a", encoding="utf-8") as fh:
            fh.write("- [[people/continue-me.names]]\n")
        with open(continuation, "w", encoding="utf-8") as fh:
            fh.write("# Continue Me: names\n\n- = CM\n")
        with open(main, encoding="utf-8") as fh:
            before_main = fh.read()
        with open(continuation, encoding="utf-8") as fh:
            before_continuation = fh.read()
        try:
            st13().rename("continue-me", "CM")
            raise AssertionError("should refuse to promote a continuation-file alias")
        except graphmd.Refused:
            pass
        with open(main, encoding="utf-8") as fh:
            assert fh.read() == before_main
        with open(continuation, encoding="utf-8") as fh:
            assert fh.read() == before_continuation
        node = st13().node("continue-me")
        assert node.title == "Continue Me" and node.other_names() == ["CM"], node.other_names()
        assert errors(root13) == [], errors(root13)
        # Kept behaviours: --to without --rel matches any relationship; a bare query lists
        # every entity; a property key alone matches any value.
        st12 = graphmd.Store(root12, "2026-12-15")
        ids12 = lambda **kw: [n.id for n, _ in st12.query(**kw)]  # noqa: E731
        any_rel = set()
        for r in st12.rels:
            any_rel |= set(ids12(rel=r, to="datastores/ledger-db"))
        assert ids12(to="datastores/ledger-db") == sorted(any_rel)
        assert len(ids12()) == len([n for n in st12.nodes.values() if not n.merged_into()])
        assert "people/ruth-abara" in ids12(prop="role")
        # Duplicate detail keys and unbalanced quotes are warnings, not silent losses.
        assert graphmd.parse_details("role: lead, role: senior", lenient=True)[2]
        assert graphmd.parse_details('met at "uni, hall, role: lead', lenient=True)[2]
        fact = graphmd.Fact(st13().node("test-person"), 99, "- role: lead (role: a, role: b)")
        assert fact.detail_notes and fact.details["role"] == "b", (fact.detail_notes, fact.details)
        for text in ("role: lead, role: senior", 'met at "uni'):
            try:
                graphmd.make_details(text=text)
                raise AssertionError("should refuse ambiguous details %r" % text)
            except graphmd.Refused:
                pass
        root16 = os.path.join(tmp, "detail-write")
        write_gm(root16, True)
        st16 = lambda: graphmd.Store(root16, "2026-12-15")  # noqa: E731
        st16().add_entity("people", "Details Test", "Details test.", key="people/details-test")
        st16().add_entity("teams", "Details Team", "Details team.", key="teams/details-team")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = graphmd.main(["graphmd.py", "add", "link", root16, "people/details-test", "member_of",
                                 "teams/details-team", "--details", "role: lead, role: senior",
                                 "--today", "2026-12-15"])
        assert code == 1 and "more than once" in err.getvalue(), (code, out.getvalue(), err.getvalue())
        assert not any(f.kind == "edge" for f in st16().node("people/details-test").facts)
        assert not any(f.kind == "edge" for f in st16().node("teams/details-team").facts)
        root14 = os.path.join(tmp, "empty-title")
        write_gm(root14, True)
        edit(os.path.join(root14, "people/alice-chen.md"), lambda t: t.replace("# Alice Chen", "# ", 1))
        probs = graphmd.Store(root14, "2026-12-15").check()
        assert any("empty '# ' title" in p[3] for p in probs), probs
        root15 = os.path.join(tmp, "date-boundary-check")
        shutil.copytree(os.path.join(HERE, "..", "examples", "company-memory"), root15)
        for name in ("people/alice-chen.md", "teams/payments.md"):
            edit(os.path.join(root15, name),
                 lambda t: t.replace("2023-06-01/2027-01-03", "2023-06-01/9999-12", 1))
        probs = graphmd.Store(root15, "2026-12-15").check()
        assert not [p for p in probs if p[0] == "error"], probs
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            assert graphmd.main(["graphmd.py", "check", root15]) == 0
        assert "out of range" not in out.getvalue(), (out.getvalue(), err.getvalue())
        print("ok  edge cases: empty keys, --from, date boundaries, flag placement, kept query behaviours")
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
