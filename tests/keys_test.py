#!/usr/bin/env python3
"""The key test: compare three ways of making keys from names in many scripts.

  python3 tests/keys_test.py build <out-dir>                 stores A, B and C of the Meridian Labs world
  python3 tests/keys_test.py prompt read|write <store-root>  the prompt for a test agent
  python3 tests/keys_test.py score <store-root> A|B|C        score a store after the write test
  python3 tests/keys_test.py answers                         the read questions and expected answers

See tests/keys_world.py for the world, the questions and the updates.
"""

import os
import sys
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import build  # noqa: E402
import graphmd  # noqa: E402
import keys_world  # noqa: E402

INTRO = ("# Meridian Labs memory\n\nWhat our assistant knows about the people, teams, offices and projects "
         "at Meridian Labs.\n\n")
STYLES = "ABC"


def use(style):
    build.use_world(keys_world, INTRO)
    build.KEY_STYLE = style
    build._KEYS.clear()


TEMPLATE_KEY_RULE = ("Its file name is its name in lower case, with `-` in place of spaces, `_`, dots and the characters "
                     "`/ \\ : * ? \" < > |`, and without other punctuation. Keep accents and letters of other scripts: "
                     "Ada Park is `people/ada-park.md` and Inês Silva is `people/inês-silva.md`.")
KEY_RULES = {  # each store's README states its own option, with names that are not in the store
    "A": "Its file name is its name in lower case with `-` for spaces. Keep accents, and keep letters of other "
         "scripts as they are: Ana Gómez is `people/ana-gómez.md` and 山本一郎 is `people/山本一郎.md`.",
    "B": "Its file name is its name in lower case with `-` for spaces. Remove accents from Latin letters (ø is o, "
         "ß is ss, ł is l), and keep letters of other scripts as they are: Ana Gómez is `people/ana-gomez.md` "
         "and 山本一郎 is `people/山本一郎.md`.",
    "C": "Its file name is its name in lower case with `-` for spaces, in Latin letters only. Remove accents, "
         "and write names from other scripts in Latin letters: Ana Gómez is `people/ana-gomez.md` and 山本一郎 "
         "is `people/yamamoto-ichiro.md`.",
}


def build_all(out_dir):
    keys_world.check_world()
    for style in STYLES:
        use(style)
        root = os.path.join(out_dir, style, "meridian-memory")
        build.write_gm(root)
        readme = os.path.join(root, "README.md")
        with open(readme, encoding="utf-8") as fh:
            text = fh.read()
        assert TEMPLATE_KEY_RULE in text
        with open(readme, "w", encoding="utf-8") as fh:
            fh.write(text.replace(TEMPLATE_KEY_RULE, KEY_RULES[style]))
        problems = graphmd.Store(root, keys_world.TODAY).check()
        print("%s  %s  %d entities, %d problems" % (style, root, len(keys_world.N), len(problems)))


def prompt(kind, root):
    tools = "tools-basic.md" if kind == "read" else "tools-edit-basic.md"
    with open(os.path.join(HERE, "prompts", "%s-keys.md" % kind), encoding="utf-8") as fh:
        template = fh.read()
    with open(os.path.join(HERE, "prompts", tools), encoding="utf-8") as fh:
        tool_rules = fh.read().rstrip("\n")
    questions = "\n".join("%d. %s" % (i, q[1]) for i, q in enumerate(keys_world.QUESTIONS, 1))
    return template.format(root=root, tool_rules=tool_rules, questions=questions, updates=keys_world.UPDATES)


def fold(text):
    return unicodedata.normalize("NFC", text).casefold()


def state_of(f):
    if f.wrong:
        return "wrong"
    return "ended" if f.ended else "current"


def score(root, style):
    use(style)
    store = graphmd.Store(root, keys_world.TODAY)
    problems = store.check()
    by_title = defaultdict(list)
    for k, n in store.nodes.items():
        by_title[fold(n.title or "")].append(k)
    facts = defaultdict(list)
    for src, rel, dst, f in store.edges():
        facts[(src, rel, dst)].append(f)

    total = passed = 0
    print("Expected changes (option %s)" % style)
    for label, src_t, rel, dst_t, state, dates in keys_world.EXPECTED:
        found = [f for s in by_title[fold(src_t)] for d in by_title[fold(dst_t)] for f in facts[(s, rel, d)]]
        ok = [f for f in found if state_of(f) == state]
        note = ""
        if ok and dates:
            k = "until" if state == "ended" else "from"
            got = {str(f.details.get(k)) for f in ok}
            if not got & dates:
                note = " (date %s, expected %s)" % (", ".join(sorted(got)), " or ".join(sorted(dates)))
        mirror = ""
        if ok:
            f = ok[0]
            s, d = f.node.id if f.arrow == "->" else f.target, f.target if f.arrow == "->" else f.node.id
            back = [g for g in store.nodes[d].facts if g.kind == "edge" and g.arrow == "<-" and g.rel == rel
                    and g.target == s and state_of(g) == state] if d in store.nodes else []
            mirror = "" if back else " MISSING OR DIFFERENT MIRROR"
        good = bool(ok) and not note and not mirror
        total += 1
        passed += good
        print("  %s %-30s %s%s%s" % ("ok  " if good else "FAIL", label,
                                     "found" if ok else "not found (%s)" % (", ".join(state_of(f) for f in found) or "absent"),
                                     note, mirror))

    print("\nKeys of new people")
    key_ok = 0
    for title, want in keys_world.NEW_KEYS.items():
        got = [k.split("/", 1)[1] for k in by_title[fold(title)]]
        good = len(got) == 1 and got[0] in want[style]
        key_ok += good
        print("  %s %-14s %s (expected %s)" % ("ok  " if good else "FAIL", title, ", ".join(got) or "no file",
                                             " or ".join(sorted(want[style]))))

    dupes = {t: ks for t, ks in by_title.items() if len(ks) > 1}
    print("\nThings with more than one file: %d%s" % (len(dupes), "".join(
        "\n  %s: %s" % (t, ", ".join(ks)) for t, ks in dupes.items())))

    touched = {(build.key(keys_world.P + "zoë-müller"), "based_in", build.key(keys_world.O + "zürich")),
               (build.key(keys_world.P + "søren-lund"), "works_on", build.key(keys_world.J + "atlas"))}
    lost = []
    for src, rel, dst, frm, until in keys_world.E:
        s, d = build.key(src), build.key(dst)
        if (s, rel, d) in touched:
            continue
        want = "ended" if until else "current"
        if not any(state_of(f) == want for f in facts.get((s, rel, d), [])):
            lost.append("%s %s %s" % (s, rel, d))
    print("Unrelated facts lost or changed: %d%s" % (len(lost), "".join("\n  " + x for x in lost[:10])))

    errors = [p for p in problems if p[0] == "error"]
    broken = [p for p in errors if "has no file" in p[3] or "index lists" in p[3]]
    print("Checker: %d errors (%d broken links), %d warnings" % (len(errors), len(broken), len(problems) - len(errors)))
    for level, where, line_no, msg in problems[:15]:
        print("  %s %s:%s %s" % (level, where, line_no, msg))
    print("\nScore: %d / %d facts; %d / %d keys; %d duplicate entities; %d broken links; %d checker errors; "
          "%d unrelated facts changed" % (passed, total, key_ok, len(keys_world.NEW_KEYS), len(dupes), len(broken),
                                          len(errors), len(lost)))


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "build":
        build_all(args[1])
    elif len(args) == 3 and args[0] == "prompt":
        print(prompt(args[1], args[2]))
    elif len(args) == 3 and args[0] == "score":
        score(args[1], args[2])
    elif args == ["answers"]:
        for qid, text, answer in keys_world.QUESTIONS:
            print("%-4s %s\n     %s" % (qid, text, answer))
    else:
        print(__doc__.strip())
        sys.exit(2)
