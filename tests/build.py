#!/usr/bin/env python3
"""Render the test world into each storage format.

  python3 tests/build.py <out-dir> [format ...]
  python3 tests/build.py --to <folder> <format>

Formats:
  gm      graphmd: one file per thing, each relationship written in both files
  gm1     graphmd variant: each relationship written once, in the file it starts from
  jsonl   one JSON lines file, as used by the MCP memory server
  prose   one markdown note per thing, relationships as sentences with untyped links
"""

import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import world  # noqa: E402
from world import E, N, RELS, TYPES  # noqa: E402

REL_ORDER = list(RELS)
FORMATS = ["gm", "gm1", "jsonl", "prose"]


def title(nid):
    return N[nid]["title"]


def type_name(nid):
    return TYPES[nid.split("/")[0]][0]


def sorted_edges(edges):
    """Grouped by relationship name; current facts before ended ones in each group."""
    return sorted(edges, key=lambda e: (REL_ORDER.index(e[1]), e[4] is not None, e[3] or "", e[2]))


# ---------------------------------------------------------------- graphmd

GM_HEAD = """# Larkspur memory

What our assistant knows about Larkspur Freight's engineering work: people, teams, services, data stores, vendors, customers, projects, incidents and decisions.

## How to read this store

- Each thing has one file. The folder is its type and the file name is its id: `people/alice-chen.md`.
- `[[people/alice-chen]]` is a link to that file. Add `.md` to get the file name.
- In a thing's file, each line that starts with `- ` is one fact about that thing.
  - `- role: staff engineer` is a property.
  - `- member_of -> [[teams/payments]]` is a relationship from this thing to another thing.
{incoming_rule}- Brackets at the end of a line give details: `(from 2023-06-01, until 2024-09-30)` are the first and last days the fact was true.
- A fact that is no longer true is struck out, like `- ~~member_of -> [[teams/routing]]~~ (from 2021-03-01, until 2023-05-31)`. Facts are never deleted.
- Text under `## Notes` is free text.

## How to change this store

1. Write one fact per line.
{add_rule}3. When a fact stops being true, strike it out and add `until` with the last day it was true{both}. Then add the new fact.
4. If a fact was never true, strike it out and add `wrong: <reason>` in the brackets.
5. To add a thing, create its file with a `# Name` line and a one-line summary, then add it to the index below.
6. Use only the relationship names listed below. Dates are YYYY-MM-DD.
"""

GM_INCOMING = """  - `- member_of <- [[people/alice-chen]]` is a relationship from another thing to this thing. In `teams/payments.md` it means "Alice Chen is a member of the Payments team".
- Every relationship is written in both files, with `->` in one and `<-` in the other. So a thing's file lists all its relationships, in both directions.
"""
GM1_INCOMING = """- Each relationship is written once, in the file of the thing it starts from. To find what links to a thing, search the store for its link, such as `[[teams/payments]]`.
"""
GM_ADD = """2. To add a relationship, add the `->` line to the file of the thing it starts from, and the matching `<-` line to the other thing's file. Both lines have the same name, brackets and strike-out; only the arrow and the link differ.
"""
GM1_ADD = """2. To add a relationship, add a `->` line to the file of the thing it starts from.
"""


def details(frm, until, extra=None):
    parts = []
    if frm:
        parts.append("from " + frm)
    if until:
        parts.append("until " + until)
    for k, v in (extra or {}).items():
        parts.append("%s: %s" % (k, v))
    return " (%s)" % ", ".join(parts) if parts else ""


def edge_line(rel, arrow, other, frm, until):
    body = "%s %s [[%s]]" % (rel, arrow, other)
    if until:
        body = "~~%s~~" % body
    return "- " + body + details(frm, until)


def gm_node(nid, mirrored):
    n = N[nid]
    lines = ["# " + n["title"], n["summary"], ""]
    if n["aka"]:
        lines.append("- aka: " + ", ".join(n["aka"]))
    for p in n["props"]:
        extra = p[2] if len(p) > 2 else {}
        lines.append("- %s: %s%s" % (p[0], p[1], details(extra.get("from"), extra.get("until"))))
    for src, rel, dst, frm, until in sorted_edges([e for e in E if e[0] == nid]):
        lines.append(edge_line(rel, "->", dst, frm, until))
    if mirrored:
        incoming = sorted_edges([e for e in E if e[2] == nid])
        if incoming:
            lines.append("")
        for src, rel, dst, frm, until in incoming:
            lines.append(edge_line(rel, "<-", src, frm, until))
    if n["notes"]:
        lines += ["", "## Notes", "", n["notes"]]
    return "\n".join(lines) + "\n"


def gm_index_line(nid):
    n = N[nid]
    aka = " (aka %s)" % ", ".join(n["aka"]) if n["aka"] else ""
    return "- [[%s]] %s%s — %s" % (nid, n["title"], aka, n["summary"])


VERSION = "0.3"        # 0.1 = round 1; 0.2 adds properties per type; 0.3 uses the seed's rules and a smaller split index
SPLIT_INDEX = False    # True: one index file per type, split by first letter when long
SPLIT_AT = 100         # entries per index file before splitting by letter (300 in 0.2)
SEED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "seed", "README.md")


def seed_rules():
    """The reading and writing rules, copied from seed/README.md."""
    with open(SEED, encoding="utf-8") as fh:
        text = fh.read()
    start = text.index("## How to read this store")
    return text[start:text.index("## Types")]


def type_properties(folder):
    """'language, customer_facing (yes or no)' from the properties used by this type."""
    values = {}
    for nid, n in N.items():
        if nid.startswith(folder + "/"):
            for p in n["props"]:
                values.setdefault(p[0], set()).add(p[1])
    parts = []
    for key, vals in values.items():
        if len(vals) <= 3 and key not in ("location", "role", "started", "date", "finished", "customer_since"):
            parts.append("%s (%s)" % (key, " or ".join(sorted(vals))))
        else:
            parts.append(key)
    return ", ".join(parts)


LARKSPUR_INTRO = ("# Larkspur memory\n\nWhat our assistant knows about Larkspur Freight's engineering work: people, teams, "
                  "services, data stores, vendors, customers, projects, incidents and decisions.\n\n")


def gm_readme(mirrored):
    if mirrored and VERSION >= "0.3":
        head = LARKSPUR_INTRO + seed_rules()
    else:
        head = GM_HEAD.format(
            incoming_rule=GM_INCOMING if mirrored else GM1_INCOMING,
            add_rule=GM_ADD if mirrored else GM1_ADD,
            both=", in both files" if mirrored else "",
        )
    out = [head, "## Types", ""]
    for folder, (tname, desc) in TYPES.items():
        props = type_properties(folder) if VERSION >= "0.2" else ""
        out.append("- `%s/` %s: %s.%s" % (folder, tname, desc, " Properties: %s." % props if props else ""))
    out += ["", "## Relationships", ""]
    for rel, (frm, to, meaning) in RELS.items():
        out.append("- `%s` %s -> %s: %s" % (rel, frm, to, meaning))
    out += ["", "## Index", ""]
    if SPLIT_INDEX:
        out.append("The index is split by type. Open the file listed for the type you need. "
                   "Each type's index lists every thing's name and other names.")
        out.append("")
        for folder in TYPES:
            ids = [nid for nid in N if nid.startswith(folder + "/")]
            out.append("- `%s/index.md`: %d %s" % (folder, len(ids), folder))
        return "\n".join(out).rstrip("\n") + "\n"
    for folder in TYPES:
        ids = [nid for nid in N if nid.startswith(folder + "/")]
        out.append("### %s (%d)" % (folder, len(ids)))
        out += [gm_index_line(nid) for nid in ids]
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def write_split_index(root, folder):
    ids = sorted(nid for nid in N if nid.startswith(folder + "/"))
    head = "# %s index\n\nEvery thing in `%s/`, one per line: link, name, other names and summary.\n\n" % (folder, folder)
    if len(ids) <= SPLIT_AT:
        with open(os.path.join(root, folder, "index.md"), "w", encoding="utf-8") as fh:
            fh.write(head + "\n".join(gm_index_line(n) for n in ids) + "\n")
        return
    groups = {}
    for nid in ids:
        groups.setdefault(nid.split("/")[1][0], []).append(nid)
    lines = ["# %s index" % folder, "",
             "%d things, split by the first letter of their file name. Open the file for the letter you need." % len(ids), ""]
    named = [nid for nid in ids if N[nid]["aka"]]
    if named and VERSION >= "0.3":
        lines += ["## Other names", ""]
        lines += ["- %s: [[%s]] %s" % (", ".join(N[nid]["aka"]), nid, N[nid]["title"]) for nid in named]
        lines += ["", "## Files", ""]
    for letter, members in sorted(groups.items()):
        lines.append("- `%s/index-%s.md`: %d things, %s to %s" % (folder, letter, len(members),
                                                                   members[0].split("/")[1], members[-1].split("/")[1]))
        with open(os.path.join(root, folder, "index-%s.md" % letter), "w", encoding="utf-8") as fh:
            fh.write(head + "\n".join(gm_index_line(n) for n in members) + "\n")
    with open(os.path.join(root, folder, "index.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def write_gm(root, mirrored=True):
    for folder in TYPES:
        os.makedirs(os.path.join(root, folder), exist_ok=True)
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(gm_readme(mirrored))
    for nid in N:
        with open(os.path.join(root, nid + ".md"), "w", encoding="utf-8") as fh:
            fh.write(gm_node(nid, mirrored))
    if SPLIT_INDEX:
        for folder in TYPES:
            write_split_index(root, folder)


# ---------------------------------------------------------------- JSON lines (MCP memory server)

SHUFFLE_JSONL = False  # True: mix the order of entities, and of relations, as a store built over time would be


def write_jsonl(root):
    os.makedirs(root, exist_ok=True)
    rows = []
    for nid, n in N.items():
        obs = [n["summary"]]
        if n["aka"]:
            obs.append("Also known as: " + ", ".join(n["aka"]))
        for p in n["props"]:
            extra = p[2] if len(p) > 2 else {}
            obs.append("%s: %s%s" % (p[0], p[1], " (from %s)" % extra["from"] if "from" in extra else ""))
        for src, rel, dst, frm, until in sorted_edges([e for e in E if e[0] == nid]):
            if until:
                obs.append("%s %s from %s until %s (no longer true)" % (rel, title(dst), frm or "an unknown date", until))
            elif frm:
                obs.append("%s %s since %s" % (rel, title(dst), frm))
        if n["notes"]:
            obs.append(n["notes"])
        rows.append({"type": "entity", "name": n["title"], "entityType": type_name(nid), "observations": obs})
    relations = []
    for src, rel, dst, frm, until in E:
        if until is None:
            relations.append({"type": "relation", "from": title(src), "to": title(dst), "relationType": rel})
    if SHUFFLE_JSONL:
        import random
        rnd = random.Random(11)
        rnd.shuffle(rows)
        rnd.shuffle(relations)
    rows += relations
    with open(os.path.join(root, "memory.jsonl"), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")


# ---------------------------------------------------------------- prose notes

VERBS = {
    "member_of": ("is a member of", "was a member of"),
    "leads": ("leads", "led"),
    "reports_to": ("reports to", "reported to"),
    "owned_by": ("is owned by", "was owned by"),
    "depends_on": ("depends on", "depended on"),
    "managed_by": ("has as its account manager", "had as its account manager"),
    "uses": ("uses", "used"),
    "works_on": ("works on", "worked on"),
    "changes": ("changes", "changed"),
    "affected": ("affected", "affected"),
    "caused_by": ("was caused by", "was caused by"),
    "commanded_by": ("was commanded by", "was commanded by"),
    "responded_to": ("responded to", "responded to"),
    "decided_by": ("was decided by", "was decided by"),
    "applies_to": ("applies to", "applied to"),
    "supersedes": ("supersedes", "superseded"),
}


def prose_note(nid):
    n = N[nid]
    first = [n["summary"]]
    if n["aka"]:
        first.append("Also known as %s." % ", ".join(n["aka"]))
    for p in n["props"]:
        extra = p[2] if len(p) > 2 else {}
        when = " since %s" % extra["from"] if "from" in extra else ""
        first.append("%s: %s%s." % (p[0].replace("_", " ").capitalize(), p[1], when))
    sentences = []
    for src, rel, dst, frm, until in sorted_edges([e for e in E if e[0] == nid]):
        verb = VERBS[rel][1 if until else 0]
        when = ""
        if until:
            when = " from %s until %s" % (frm, until) if frm else " until %s" % until
        elif frm:
            when = " since %s" % frm
        sentences.append("%s %s [[%s]]%s." % (n["title"], verb, title(dst), when))
    parts = ["# " + n["title"], "", " ".join(first)]
    if sentences:
        parts += ["", " ".join(sentences)]
    if n["notes"]:
        parts += ["", n["notes"]]
    return "\n".join(parts) + "\n"


def write_prose(root):
    os.makedirs(root, exist_ok=True)
    idx = ["# Index", "", "All notes in this folder, by type.", ""]
    for folder, (tname, _) in TYPES.items():
        idx.append("## %s" % folder.capitalize())
        idx.append("")
        for nid in [x for x in N if x.startswith(folder + "/")]:
            n = N[nid]
            aka = " Also known as %s." % ", ".join(n["aka"]) if n["aka"] else ""
            idx.append("- [[%s]] (%s) — %s%s" % (n["title"], tname, n["summary"], aka))
        idx.append("")
    with open(os.path.join(root, "index.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(idx).rstrip("\n") + "\n")
    for nid in N:
        with open(os.path.join(root, N[nid]["title"] + ".md"), "w", encoding="utf-8") as fh:
            fh.write(prose_note(nid))


WRITERS = {
    "gm": lambda root: write_gm(root, True),
    "gm1": lambda root: write_gm(root, False),
    "jsonl": write_jsonl,
    "prose": write_prose,
}

ENTRY = {"gm": "README.md", "gm1": "README.md", "jsonl": "memory.jsonl", "prose": "index.md"}


def build(out_dir, formats=FORMATS):
    world.check_world()
    for fmt in formats:
        root = os.path.join(out_dir, fmt)
        if os.path.exists(root):
            shutil.rmtree(root)
        WRITERS[fmt](root)
    return {fmt: os.path.join(out_dir, fmt) for fmt in formats}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__.strip())
        sys.exit(2)
    if sys.argv[1] == "--to":  # build one format straight into a folder
        world.check_world()
        WRITERS[sys.argv[3]](sys.argv[2])
        sys.exit(0)
    paths = build(sys.argv[1], sys.argv[2:] or FORMATS)
    for fmt, p in paths.items():
        print("%-6s %s" % (fmt, p))
