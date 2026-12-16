#!/usr/bin/env python3
"""Checks that need no agent: round trip, checker, sizes and a read-cost model.

  uv run --with tiktoken python tests/static.py <build-dir>

<build-dir> is the output of tests/build.py. Token counts use the o200k_base
encoding from tiktoken as a stand-in for Claude's tokenizer; without tiktoken
the script falls back to characters / 4.
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import graphmd  # noqa: E402
from build import ENTRY, FORMATS, build, key, world_id  # noqa: E402
from questions import answer_key  # noqa: E402
from world import E, N, RELS, TYPES  # noqa: E402

try:
    import tiktoken
    _enc = tiktoken.get_encoding("o200k_base")

    def tokens(text):
        return len(_enc.encode(text))
    TOKENIZER = "o200k_base"
except ImportError:  # pragma: no cover
    def tokens(text):
        return len(text) // 4
    TOKENIZER = "chars/4"

TYPE_FOLDER = {v[0]: k for k, v in TYPES.items()}


def file_tokens(path):
    with open(path, encoding="utf-8") as fh:
        return tokens(fh.read())


def round_trip(gm_root):
    """Parse the graphmd store and compare it with the world, fact by fact."""
    store = graphmd.Store(gm_root)
    problems = store.check()
    got = set()
    for src, rel, dst, f in store.edges():
        got.add((world_id(src), rel, world_id(dst), f.details.get("from"), f.details.get("until")))
    want = set(E)
    props_ok = all(
        sorted((f.key, f.value) for f in store.nodes[key(nid)].facts if f.kind == "prop")
        == sorted((p[0], p[1]) for p in N[nid]["props"])
        for nid in N
    )
    return dict(problems=len(problems), missing=sorted(want - got), extra=sorted(got - want),
                things=len(store.nodes), props_ok=props_ok)


def source_folders(rel):
    """Folders whose files can hold the start of this relationship."""
    text = RELS[rel][0].replace(" or ", ", ")
    return [TYPE_FOLDER[x.strip()] for x in text.split(",") if x.strip() in TYPE_FOLDER]


def read_cost(paths):
    """Tokens an agent with only read-file must read to answer each question."""
    sizes = {}
    for fmt, root in paths.items():
        for dirpath, _, files in os.walk(root):
            for name in files:
                full = os.path.join(dirpath, name)
                sizes[(fmt, os.path.relpath(full, root))] = file_tokens(full)

    def node_file(fmt, nid):
        return key(nid) + ".md" if fmt in ("gm", "gm1") else N[nid]["title"] + ".md"

    def all_files(fmt):
        return [k[1] for k in sizes if k[0] == fmt and k[1] != ENTRY[fmt]]

    def index_files(fmt, nid):
        """For a store whose index is split: the type's index, and the part that lists this thing."""
        folder = nid.split("/")[0]
        if (fmt, folder + "/_index.md") not in sizes:
            return set()
        files = {folder + "/_index.md"}
        with open(os.path.join(paths[fmt], folder, "_index.md"), encoding="utf-8") as fh:
            parts = re.findall(r"^- `(%s/_index-\d+\.md)` (\S+)" % re.escape(folder), fh.read(), re.M)
        before = [f for f, first in parts if first <= key(nid).split("/", 1)[1]]
        if parts:
            files.add(before[-1] if before else parts[0][0])
        return files

    rows = []
    for q, _, w in answer_key():
        row = {"id": q["id"]}
        for fmt in paths:
            if fmt == "jsonl":
                row[fmt] = sizes[(fmt, ENTRY[fmt])]
                continue
            files = {node_file(fmt, n) for n in w.opened}
            if fmt in ("gm", "gm1"):  # index entries for the things the question names; links reach the rest
                named = [n for n in w.opened if N[n]["title"].lower() in q["text"].lower()
                         or any(a.lower() in q["text"].lower() for a in N[n]["aka"])] or w.opened[:1]
                files.update(f for n in named for f in index_files(fmt, n))
            for rel in w.reverse if fmt != "gm" else []:
                if fmt == "gm1":
                    files.update(f for f in all_files(fmt) if f.split("/")[0] in source_folders(rel))
                else:  # prose notes have no types or backlinks: read every note
                    files.update(all_files(fmt))
            row[fmt] = sizes[(fmt, ENTRY[fmt])] + sum(sizes[(fmt, f)] for f in files)
        rows.append(row)
    return rows, sizes


def main(out_dir):
    paths = build(out_dir, FORMATS)
    report = {"tokenizer": TOKENIZER}

    rt = round_trip(paths["gm"])
    report["round_trip"] = rt
    print("Round trip (graphmd -> graph -> compare with world)")
    print("  things parsed: %d of %d" % (rt["things"], len(N)))
    print("  relationships missing: %d, extra: %d, properties match: %s" % (len(rt["missing"]), len(rt["extra"]), rt["props_ok"]))
    print("  checker problems: %d" % rt["problems"])

    rows, sizes = read_cost(paths)
    print("\nStore size (%s tokens)" % TOKENIZER)
    totals = {}
    for fmt in paths:
        totals[fmt] = sum(v for k, v in sizes.items() if k[0] == fmt)
        files = sum(1 for k in sizes if k[0] == fmt)
        print("  %-6s %7d tokens in %3d files   entry file %-13s %6d tokens"
              % (fmt, totals[fmt], files, ENTRY[fmt], sizes[(fmt, ENTRY[fmt])]))
    report["size"] = totals

    print("\nRead cost with basic tools: tokens of stored data read, entry file included")
    print("  %-4s %8s %8s %8s %8s" % ("q", *paths))
    for r in rows:
        print("  %-4s %8d %8d %8d %8d" % (r["id"], *[r[f] for f in paths]))
    med = {f: sorted(r[f] for r in rows)[len(rows) // 2] for f in paths}
    print("  %-4s %8d %8d %8d %8d" % ("med", *[med[f] for f in paths]))
    report["read_cost"] = rows
    with open(os.path.join(out_dir, "static-report.json"), "w") as fh:
        json.dump(report, fh, indent=1, default=str)
    return 0 if not rt["missing"] and not rt["extra"] and rt["props_ok"] and rt["problems"] == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__.strip())
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
