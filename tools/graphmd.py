#!/usr/bin/env python3
"""graphmd: parse, check and repair a graphmd store (format version 0.8, see SPEC.md).

A store is a folder with a README.md (rules, types, relationship names, index)
and one markdown file per entity, at <type-folder>/<key>.md.

Usage:
  graphmd.py check <store>            report problems (exit 1 on errors)
  graphmd.py stats <store>            counts of entities, facts and relationships
  graphmd.py show <store> <key>       facts about one entity, both directions
  graphmd.py fix <store>              add missing mirror lines and index lines

Options:
  --write-once        the store writes each relationship only in the file it
                      starts from: missing <- lines are not errors, and fix
                      does not add them
  --today=YYYY-MM-DD  the date used to find facts whose end date has passed

Only the Python standard library is used. Works on Python 3.9+.
"""

import datetime
import os
import re
import sys
import unicodedata
from collections import defaultdict

LINK = r"\[\[(?P<target>[^\]|#]+)(?:\|[^\]]*)?\]\]"
ANY_LINK_RE = re.compile(LINK)

# Facts, matched after the strike-out marks and the details in brackets are removed.
NAME_RE = re.compile(r"^(?:(?P<word>[^\s=\[\]]+)\s+)?=\s+(?P<value>\S.*)$")     # - aka = Sammy, - = Sammy
CONT_RE = re.compile(r"^" + LINK + r"$")                                         # - [[teams/platform.member_of]]
PROP_RE = re.compile(r"^(?P<key>[^\s:=\[\]]+):\s+(?P<value>.+)$")
TAIL_RE = re.compile(r"^(?P<body>.*?)\s*\((?P<details>[^()]*)\)\s*$")
EDGE_TAIL_RE = re.compile(r"^(?P<rel>[^\s\[\]~]+)\s+(?P<arrow><->|->|<-)\s+" + LINK + r"(?P<tail>.*)$")
BRACKETS_RE = re.compile(r"^(?:\s*\([^()]*\))*\s*$")                                 # (role: baker) (2025-04/..)
LOOKS_LIKE_EDGE_RE = re.compile(r"\s(?:<->|->|<-)\s+" + LINK)

# Details in brackets.
DATE_RE = re.compile(r"^\d{4}(?:-\d{2}(?:-\d{2})?)?$")
DATEISH = r"[0-9][0-9A-Za-z?\-]*"
RANGE_RE = re.compile(r"^(?P<start>%s)?/(?P<end>%s|\.\.)?$" % (DATEISH, DATEISH))
ONE_DATE_RE = re.compile(r"^\d{4}[0-9A-Za-z?\-]*$")
DETAIL_KV_RE = re.compile(r"^(?P<key>[^\s:,]+):\s*(?P<value>.+)$")
DATE_KEYS = ("range", "from", "until", "on", "open", "end_unknown", "text", "!")

# README and index lines, recognised by shape.
INDEX_RE = re.compile(r"^- " + LINK + r"\s*(?P<rest>.*)$")
TYPE_DECL_RE = re.compile(r"^- `(?P<folder>[^`/]+)/`:?\s*(?P<desc>.*)$")
REL_DECL_RE = re.compile(r"^- `(?P<rel>[^`/]+)`(?P<rest>.*)$")
DETAIL_DECL_RE = re.compile(r"^- `(?P<key>[^`/]+):`\s*(?P<desc>.*)$")                  # - `told:` when we learned it
SIDE = r"(?:`[^`]+/`[\s,]*)+"     # `services/` `datastores/`, or leniently `services/ datastores/`
REL_ENDS_RE = re.compile(r"^\s*(?P<src>%s)(?P<arrow><->|->)\s*(?P<dst>%s)" % (SIDE, SIDE))
POINTER_RE = re.compile(r"^- `(?P<target>[^`]+\.md)`")                          # - `people/_index.md`
PART_RE = re.compile(r"^- `(?P<file>[^`]+/_?index-\d+\.md)`\s*(?P<target>\S*)")  # - `people/_index-2.md` hannah-brooks
INDEX_FILE_RE = re.compile(r"^_?index(?:-\d+)?\.md$")    # _index.md, _index-2.md; before 0.7, index.md and index-2.md
OTHER_NAME_RE = re.compile(r"^- (?P<name>.+?) = " + LINK + r"\s*$")              # - Ally = [[people/alice-chen]]

THING_LINES = 80


def side_folders(side):
    """The folders on one side of a relationship's declaration, and whether any backticks hold more than one."""
    groups = re.findall(r"`([^`]+)`", side)
    folders = [word[:-1] for group in groups for word in group.split() if word.endswith("/")]
    return folders, any(len(group.split()) > 1 for group in groups)


def nfc(text):
    return unicodedata.normalize("NFC", text)


class Fact:
    """One `- ` line in an entity's file.

    kind is one of: edge (relationship), name (an alternative name), same_as (merged
    into the linked entity), cont (more facts in the linked file), prop, note."""

    def __init__(self, node, line_no, text, path=None):
        self.node = node
        self.path = path or node.path
        self.line_no = line_no
        self.text = text
        self.kind = "note"
        self.rel = self.arrow = self.target = None
        self.key = self.value = None
        self.details = {}
        self.bad_dates = []
        body = text[2:].strip()
        self.ended = body.startswith("~~")
        if self.ended:
            body = body.replace("~~", "").strip()  # the strike-out may also cover the brackets
        # After a relationship's link, everything in brackets is details, in one group or several.
        m = EDGE_TAIL_RE.match(body)
        if m and BRACKETS_RE.match(m.group("tail")):
            self.kind = "edge"
            self.rel, self.arrow, self.target = m.group("rel"), m.group("arrow"), nfc(m.group("target").strip())
            groups = re.findall(r"\(([^()]*)\)", m.group("tail"))
            if groups:
                self.details, self.bad_dates = parse_details(", ".join(groups), lenient=True)
            return
        # On other lines, brackets hold details only if everything in them is a detail: `(Payments)` is text.
        m = TAIL_RE.match(body)
        if m and m.group("body"):
            details = parse_details(m.group("details"))
            if details is not None:
                body = m.group("body")
                self.details, self.bad_dates = details
        m = NAME_RE.match(body)
        if m:
            self.key, self.value = m.group("word"), m.group("value").strip()
            link = CONT_RE.match(self.value)
            if link:
                self.kind, self.target = "same_as", nfc(link.group("target").strip())
            else:
                self.kind = "name"
            return
        m = CONT_RE.match(body)
        if m:
            self.kind, self.target = "cont", nfc(m.group("target").strip())
            return
        m = PROP_RE.match(body)
        if m:
            self.kind = "prop"
            self.key, self.value = m.group("key"), m.group("value").strip()
            return
        self.value = body

    @property
    def wrong(self):
        return "!" in self.details

    @property
    def current(self):
        return not self.ended

    def mirror_key(self):
        """What the matching line in the other file must contain."""
        return (self.rel, self.ended, render_details(self.details))


def parse_details(text, lenient=False):
    """'2022-02-01/2024-09-30, role: reviewer, ! typo' -> (details, bad dates).

    Returns None when the brackets are not details, for example '(Payments)'. With lenient
    (after a relationship's link), other words are kept as a note on the fact instead.
    The keys `from` and `until` hold the first and last days of the range."""
    out, bad = {}, []
    bang = outside_quotes(text, "!")   # `!` and its reason come last; a `!` inside quotes is part of a value
    if bang is not None:
        out["!"] = text[bang + 1:].strip()
        text = text[:bang]
    for part in split_details(text):
        r = RANGE_RE.match(part)
        if r and (r.group("start") or r.group("end")) and "range" not in out:
            out["range"] = part
            if r.group("start"):
                out["from"] = r.group("start")
            end = r.group("end")
            if end == "..":
                out["open"] = True
            elif end:
                out["until"] = end
            else:
                out["end_unknown"] = True
            bad += [d for d in (r.group("start"), end) if d and d != ".." and not valid_date(d)]
            continue
        if ONE_DATE_RE.match(part) and "range" not in out:
            out["range"] = out["on"] = out["from"] = out["until"] = part
            bad += [part] if not valid_date(part) else []
            continue
        kv = DETAIL_KV_RE.match(part)
        if kv:
            out[kv.group("key")] = kv.group("value").strip()
            continue
        if not lenient:
            return None
        if part == "/" and "range" not in out:  # an empty range: no dates are known
            out["range"] = part
            continue
        out.setdefault("text", []).append(part)
    return out, bad


def outside_quotes(text, char):
    """Index of the first `char` outside double quotes that starts the text or follows a space or comma."""
    quoted = False
    for i, ch in enumerate(text):
        if ch == '"':
            quoted = not quoted
        elif ch == char and not quoted and (i == 0 or text[i - 1] in ", \t"):
            return i
    return None


def split_details(text):
    """Split details at commas, except inside double quotes: 'quote: "a, b", by: x' gives two parts."""
    parts, buf, quoted = [], [], False
    for ch in text:
        if ch == '"':
            quoted = not quoted
        if ch == "," and not quoted:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    parts.append("".join(buf))
    return [p.strip() for p in parts if p.strip()]


def render_details(details):
    """The canonical text inside the brackets, without the brackets."""
    parts = [details["range"]] if "range" in details else []
    parts += ["%s: %s" % (k, v) for k, v in details.items() if k not in DATE_KEYS]
    parts += details.get("text", [])
    if "!" in details:
        parts.append(("! " + details["!"]).strip())
    return ", ".join(parts)


def valid_date(text):
    if not DATE_RE.match(text):
        return False
    parts = [int(p) for p in text.split("-")] + [1, 1]
    try:
        datetime.date(parts[0], parts[1], parts[2])
        return True
    except ValueError:
        return False


def first_day(text):
    return text + ["-01-01", "-01"][text.count("-")] if text.count("-") < 2 else text


def last_day(text):
    if text.count("-") == 0:
        return text + "-12-31"
    if text.count("-") == 1:
        y, m = int(text[:4]), int(text[5:7])
        nxt = datetime.date(y + (m == 12), m % 12 + 1, 1)
        return (nxt - datetime.timedelta(days=1)).isoformat()
    return text


class Node:
    def __init__(self, node_id, path):
        self.id = node_id
        self.type_folder = node_id.split("/")[0]
        self.path = path
        self.title = None
        self.summary = []
        self.facts = []
        self.notes = []
        self.line_count = 0

    def props(self, key, current_only=True):
        return [f.value for f in self.facts
                if f.kind == "prop" and f.key == key and (f.current or not current_only)]

    def other_names(self):
        return [f.value for f in self.facts if f.kind == "name" and f.current]

    def merged_into(self):
        return next((f.target for f in self.facts if f.kind == "same_as" and f.current), None)


class Store:
    def __init__(self, root, today=None):
        self.root = os.path.abspath(root)
        self.today = today or datetime.date.today().isoformat()
        self.nodes = {}
        self.types = {}          # folder -> description
        self.rels = {}           # relationship name -> description
        self.rel_ends = {}       # relationship -> (source folders, target folders)
        self.symmetric = set()   # relationships declared with <->, which read the same both ways
        self.detail_keys = {}    # key used in details -> description (optional in a README)
        self.index = {}          # key -> (file, line_no, text after the link)
        self.index_files = []
        self.files = {}          # key -> path, for entities and continuation files
        self.problems = []
        self._load()

    # ---------- loading ----------
    def _load(self):
        readme = os.path.join(self.root, "README.md")
        if os.path.exists(readme):
            self._load_readme(readme)
        else:
            self.problem("error", "README.md", 0, "store has no README.md")
        continuations = []
        for folder in sorted(os.listdir(self.root)):
            fpath = os.path.join(self.root, folder)
            if folder.startswith(".") or not os.path.isdir(fpath):
                continue
            names = sorted(os.listdir(fpath))
            new_style = any(INDEX_FILE_RE.match(n) and n.startswith("_") for n in names)
            for name in names:
                if not name.endswith(".md"):
                    continue
                old_style = INDEX_FILE_RE.match(name) and not name.startswith("_") and not new_style
                if name == "README.md" or (INDEX_FILE_RE.match(name) and name.startswith("_")) or old_style:
                    self._load_index_file(os.path.join(fpath, name))
                    if old_style:
                        self.problem("warning", folder + "/" + name, 0,
                                     "since graphmd 0.7 index files start with _: rename it to _%s" % name)
                    continue
                if name.startswith("_"):
                    self.problem("warning", folder + "/" + name, 0, "file name starts with _ but is not an index file")
                    continue
                key = nfc(folder + "/" + name[:-3])
                if key != folder + "/" + name[:-3]:
                    self.problem("warning", folder + "/" + name, 0, "file name is not in Unicode composed form (NFC)")
                self.files[key] = os.path.join(fpath, name)
                if "." in name[:-3]:
                    continuations.append(key)
                else:
                    self._load_node(key, os.path.join(fpath, name))
        for key in continuations:
            base = key.split(".", 1)[0]
            if base in self.nodes:
                self._load_facts(self.nodes[base], self.files[key])
                with open(self.files[key], encoding="utf-8") as fh:
                    first = next((l for l in fh if l.strip()), "")
                if not first.startswith("# "):
                    self.problem("error", os.path.relpath(self.files[key], self.root), 1,
                                 "continuation file does not start with a '# ' line")
            else:
                self.problem("error", os.path.relpath(self.files[key], self.root), 0,
                             "continuation file for [[%s]], which has no file" % base)

    def _load_readme(self, path):
        with open(path, encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                line = line.rstrip("\n")
                m = TYPE_DECL_RE.match(line)
                if m:
                    self.types[nfc(m.group("folder"))] = m.group("desc")
                    continue
                m = DETAIL_DECL_RE.match(line)
                if m:
                    self.detail_keys[m.group("key")] = m.group("desc")
                    continue
                m = REL_DECL_RE.match(line)
                if m and not m.group("rel").endswith(".md"):
                    rel = m.group("rel")
                    self.rels[rel] = m.group("rest")
                    ends = REL_ENDS_RE.match(m.group("rest"))
                    if ends:
                        (src, joined_src), (dst, joined_dst) = side_folders(ends.group("src")), side_folders(ends.group("dst"))
                        self.rel_ends[rel] = (set(map(nfc, src)), set(map(nfc, dst)))
                        if joined_src or joined_dst:
                            self.problem("warning", os.path.relpath(path, self.root), i,
                                         "put each folder in its own backticks: `a/` `b/`, not `a/ b/`")
                        if ends.group("arrow") == "<->":
                            self.symmetric.add(rel)
                    continue
                self._index_line(path, i, line)

    def _load_index_file(self, path):
        self.index_files.append(path)
        with open(path, encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                self._index_line(path, i, line.rstrip("\n"))

    def _index_line(self, path, i, line):
        m = INDEX_RE.match(line)
        if not m:
            return
        target = nfc(m.group("target").strip())
        where = os.path.relpath(path, self.root)
        if target in self.index:
            self.problem("warning", where, i, "[[%s]] is listed in the index more than once" % target)
        self.index[target] = (where, i, m.group("rest"))

    def _load_node(self, node_id, path):
        node = Node(node_id, path)
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        node.line_count = len([l for l in lines if l.strip()])
        for line in lines:
            if line.startswith("# ") and node.title is None:
                node.title = line[2:].strip()
            elif line.startswith("## ") or line.startswith("- "):
                break
            elif line.strip() and node.title is not None:
                node.summary.append(line.strip())
        self._load_facts(node, path)
        self.nodes[node_id] = node

    def _load_facts(self, node, path):
        """Facts are the `- ` lines above the file's first `## ` heading; the rest is free text."""
        in_notes = False
        with open(path, encoding="utf-8") as fh:
            for i, line in enumerate(fh.read().split("\n"), 1):
                if line.startswith("## "):
                    in_notes = True
                elif in_notes:
                    node.notes.append(line)
                elif line.startswith("- "):
                    node.facts.append(Fact(node, i, line, path))

    def problem(self, level, where, line_no, msg):
        self.problems.append((level, where, line_no, msg))

    # ---------- graph views ----------
    def edges(self, include_ended=True):
        """Relationships as (src, rel, dst, fact), read from the `->` lines.

        A `<->` line reads the same both ways; each file's line gives the link from that entity."""
        for node in self.nodes.values():
            for f in node.facts:
                if f.kind == "edge" and f.arrow in ("->", "<->") and (include_ended or f.current):
                    yield node.id, f.rel, f.target, f
        # Relationships that only exist as a `<-` line still count.
        for node in self.nodes.values():
            for f in node.facts:
                if f.kind == "edge" and f.arrow == "<-" and not self._has_forward(f.target, f.rel, node.id):
                    if include_ended or f.current:
                        yield f.target, f.rel, node.id, f

    def _has_forward(self, src, rel, dst):
        src_node = self.nodes.get(src)
        return bool(src_node) and any(f.kind == "edge" and f.arrow == "->" and f.rel == rel and f.target == dst
                                      for f in src_node.facts)

    def out(self, node_id, rel=None, current=True):
        return [(r, d, f) for s, r, d, f in self.edges(not current) if s == node_id and (rel is None or r == rel)]

    def into(self, node_id, rel=None, current=True):
        return [(r, s, f) for s, r, d, f in self.edges(not current) if d == node_id and (rel is None or r == rel)]

    # ---------- checks ----------
    def check(self, mirrored=True):
        """The rules in SPEC.md, "Rules a valid store follows". Musts are errors, shoulds are warnings."""
        rel_path = lambda p: os.path.relpath(p, self.root)
        forward = defaultdict(list)   # (src, dst) -> facts with ->
        backward = defaultdict(list)  # (src, dst) -> facts with <-
        both_ways = defaultdict(list)  # (this, other) -> facts with <->
        names = defaultdict(list)
        folded = defaultdict(list)
        for node in self.nodes.values():
            where = rel_path(node.path)
            folded[node.id.casefold()].append(node.id)
            if node.title is None:
                self.problem("error", where, 1, "no '# Title' line")
            if self.types and node.type_folder not in self.types:
                self.problem("error", where, 1, "folder '%s/' is not declared in README.md" % node.type_folder)
            if node.id not in self.index and not node.merged_into():
                self.problem("error", where, 1, "not listed in the index")
            if node.id != node.id.lower():
                self.problem("warning", where, 1, "key has upper-case letters")
            if node.line_count > THING_LINES:
                self.problem("warning", where, 1, "file has %d lines; consider splitting it" % node.line_count)
            for f in node.facts:
                where = rel_path(f.path)
                self._check_dates(f, where)
                if f.kind == "name":
                    names[f.value.casefold()].append(node.id)
                if f.kind == "note" and LOOKS_LIKE_EDGE_RE.search(f.text):
                    self.problem("warning", where, f.line_no,
                                 "looks like a relationship but cannot be read as one; check the brackets at the end")
                for link in ANY_LINK_RE.finditer(f.text):
                    target = nfc(link.group("target").strip())
                    if target not in self.files:
                        self.problem("error", where, f.line_no, "link [[%s]] has no file %s.md" % (target, target))
                    elif link.group("target").strip() != target:
                        self.problem("warning", where, f.line_no, "link is not in Unicode composed form (NFC)")
                if f.kind != "edge" or f.target not in self.nodes:
                    continue
                if self.rels and f.rel not in self.rels:
                    self.problem("error", where, f.line_no, "relationship '%s' is not declared in README.md" % f.rel)
                tgt_folder = f.target.split("/")[0]
                if f.rel in self.symmetric and f.arrow != "<->":
                    self.problem("warning", where, f.line_no,
                                 "'%s' reads the same both ways; write it with <-> in both files" % f.rel)
                if f.arrow == "<->" and f.rel in self.rels and f.rel not in self.symmetric:
                    self.problem("warning", where, f.line_no,
                                 "'%s' is written with <-> but README.md declares it with ->" % f.rel)
                if f.rel in self.rel_ends and f.arrow == "<->":
                    srcs, dsts = self.rel_ends[f.rel]
                    if not ((node.type_folder in srcs and tgt_folder in dsts) or
                            (node.type_folder in dsts and tgt_folder in srcs)):
                        self.problem("error", where, f.line_no, "'%s' joins %s and %s, not %s and %s"
                                     % (f.rel, " or ".join(sorted(srcs)), " or ".join(sorted(dsts)),
                                        node.type_folder, tgt_folder))
                if f.rel in self.rel_ends and f.arrow == "->":
                    srcs, dsts = self.rel_ends[f.rel]
                    if node.type_folder not in srcs:
                        self.problem("error", where, f.line_no, "'%s' should start from %s, not %s"
                                     % (f.rel, " or ".join(sorted(srcs)), node.type_folder))
                    if tgt_folder not in dsts:
                        self.problem("error", where, f.line_no, "'%s' should point to %s, not %s"
                                     % (f.rel, " or ".join(sorted(dsts)), tgt_folder))
                if f.arrow == "->":
                    forward[(node.id, f.target)].append(f)
                elif f.arrow == "<-":
                    backward[(f.target, node.id)].append(f)
                else:
                    both_ways[(node.id, f.target)].append(f)
        # Every -> needs a matching <- in the other file, and the other way round.
        # A store that writes each relationship once (mirrored=False) skips this check.
        if not mirrored:
            forward, backward, both_ways = {}, {}, {}
        for (src, dst), facts in forward.items():
            for f in facts:
                if not any(b.rel == f.rel and b.mirror_key() == f.mirror_key() for b in backward.get((src, dst), [])):
                    other = [b for b in backward.get((src, dst), []) if b.rel == f.rel]
                    msg = ("line differs from its mirror in %s line %d" % (rel_path(other[0].path), other[0].line_no)) \
                        if other else ("missing mirror line in %s.md: '- %s <- [[%s]]'" % (dst, f.rel, src))
                    self.problem("error", rel_path(f.path), f.line_no, msg)
        for (src, dst), facts in backward.items():
            for b in facts:
                if not any(f.rel == b.rel for f in forward.get((src, dst), [])):
                    self.problem("error", rel_path(b.path), b.line_no,
                                 "missing mirror line in %s.md: '- %s -> [[%s]]'" % (src, b.rel, dst))
        # A <-> line needs the same <-> line, pointing back, in the other file.
        for (this, other_id), facts in both_ways.items():
            for f in facts:
                back = [g for g in both_ways.get((other_id, this), []) if g.rel == f.rel]
                if not any(g.mirror_key() == f.mirror_key() for g in back):
                    msg = ("line differs from its mirror in %s line %d" % (rel_path(back[0].path), back[0].line_no)) \
                        if back else ("missing mirror line in %s.md: '- %s <-> [[%s]]'" % (other_id, f.rel, this))
                    self.problem("error", rel_path(f.path), f.line_no, msg)
        for target, (where, line_no, _) in self.index.items():
            if target not in self.nodes:
                self.problem("error", where, line_no, "index lists [[%s]] but there is no file %s.md" % (target, target))
        for keys in folded.values():
            if len(keys) > 1:
                self.problem("error", "", 0, "keys differ only in case: %s" % ", ".join(sorted(keys)))
        for name, ids in names.items():
            if len(set(ids)) > 1:
                self.problem("note", "", 0, "alternative name '%s' is used by %s" % (name, ", ".join(sorted(set(ids)))))
        return self.problems

    def _check_dates(self, f, where):
        d = f.details
        for bad in f.bad_dates:
            self.problem("error", where, f.line_no, "'%s' is not a date like 2024-06-30" % bad)
        if f.bad_dates:
            return
        if d.get("from") and d.get("until") and first_day(d["from"]) > last_day(d["until"]):
            self.problem("error", where, f.line_no, "starts after it ends")
        if f.wrong and not f.ended:
            self.problem("error", where, f.line_no, "a fact marked ! must be struck out")
        if d.get("open") and f.ended and not f.wrong:
            self.problem("error", where, f.line_no, "a struck-out fact cannot have an open end (/..) unless it is marked !")
        if d.get("until") and not d.get("on") and not f.ended and last_day(d["until"]) < self.today:
            self.problem("warning", where, f.line_no, "end date has passed but the fact is not struck out")

    # ---------- repair ----------
    def fix(self, mirrored=True):
        """Add missing mirror lines and index lines. Returns a list of changes."""
        changes = []
        for node in list(self.nodes.values()):
            for f in node.facts:
                if not mirrored or f.kind != "edge" or f.target not in self.nodes:
                    continue
                other = self.nodes[f.target]
                want_arrow = MIRROR_ARROW[f.arrow]
                if any(g.kind == "edge" and g.arrow == want_arrow and g.rel == f.rel and g.target == node.id
                       for g in other.facts):
                    continue
                line = mirror_line(f, node.id)
                append_fact(other.path, line)
                other.facts.append(Fact(other, -1, line))
                changes.append("%s.md: %s" % (other.id, line))
        for n in sorted((n for n in self.nodes.values() if n.id not in self.index and not n.merged_into()),
                        key=lambda n: n.id):
            path, line = self._add_to_index(n)
            changes.append("%s: %s" % (os.path.relpath(path, self.root), line))
        return changes

    def _add_to_index(self, node):
        """Add an index line for an entity in the file where this store keeps its type's index.

        - Small store: under the `### <folder>` heading in README.md, added if missing.
        - Index split by type: in `<folder>/_index.md`, created (with a line in README.md) if missing.
        - Index split into parts: in the part whose first key comes at or before this key.
          Alternative names also go in `<folder>/_index.md`.
        A folder that still has an `index.md` from before 0.7 keeps using it.
        Returns the file changed and the line added."""
        folder, name = node.id.split("/", 1)
        title = node.title or node.id
        others = node.other_names()
        line = "- [[%s]] %s%s" % (node.id, title, "".join(" = " + n for n in others))
        if node.summary:
            line += ": " + node.summary[0]
        readme = os.path.join(self.root, "README.md")
        folder_path = os.path.join(self.root, folder)
        old = os.path.exists(os.path.join(folder_path, "index.md")) and \
            not os.path.exists(os.path.join(folder_path, "_index.md"))
        stem = "index" if old else "_index"
        type_index = os.path.join(folder_path, stem + ".md")
        parts = [f for f in os.listdir(folder_path) if re.match(r"^%s-\d+\.md$" % stem, f)]
        if parts and os.path.exists(type_index):
            with open(type_index, encoding="utf-8") as fh:
                listed = [m for m in (PART_RE.match(l.rstrip("\n")) for l in fh) if m]
            before = [m for m in listed if nfc(m.group("target")) <= name]
            chosen = (before[-1] if before else listed[0]).group("file") if listed else folder + "/" + sorted(parts)[0]
            for other in others:
                insert_sorted(type_index, "- %s = [[%s]]" % (other, node.id), node.id, OTHER_NAME_RE)
            target = os.path.join(self.root, chosen)
        elif os.path.exists(type_index):
            target = type_index
        elif self.index_files:  # other types keep their index in their own folder, so this one does too
            new_index_file(type_index, folder)
            insert_sorted(readme, "- `%s/%s.md`" % (folder, stem), "%s/%s.md" % (folder, stem), POINTER_RE)
            self.index_files.append(type_index)
            target = type_index
        else:
            insert_sorted(readme, line, node.id, INDEX_RE, sub="### " + folder)
            return readme, line
        insert_sorted(target, line, node.id, INDEX_RE)
        return target, line


MIRROR_ARROW = {"->": "<-", "<-": "->", "<->": "<->"}


def mirror_line(f, this_id):
    body = "%s %s [[%s]]" % (f.rel, MIRROR_ARROW[f.arrow], this_id)
    if f.ended:
        body = "~~%s~~" % body
    if f.details:
        body += " (%s)" % render_details(f.details)
    return "- " + body


def append_fact(path, line):
    """Insert a fact after the last `- ` line before any `## ` heading."""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    insert_at = None
    for i, l in enumerate(lines):
        if l.startswith("## "):
            break
        if l.startswith("- "):
            insert_at = i + 1
    if insert_at is None:
        insert_at = len(lines)
        while insert_at > 0 and lines[insert_at - 1] == "":
            insert_at -= 1
    lines.insert(insert_at, line)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def new_index_file(path, folder):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# %s\n\nEvery entity in `%s/`, one per line: link, name, alternative names and summary.\n" % (folder, folder))


def insert_sorted(path, line, key, pattern, sub=None):
    """Insert a line among the lines that match `pattern`, in the order of their `target` group.
    If those lines are not in order, add it after the last of them.

    With `sub`, only under that `### ` heading, which is added at the end of the file if missing."""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().rstrip("\n").split("\n")
    start, end = 0, len(lines)
    if sub:
        head = next((i for i, l in enumerate(lines) if l.strip() == sub), None)
        if head is None:
            lines += ["", sub, "", line]
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
            return
        start = head + 1
        end = next((i for i in range(start, end) if lines[i].startswith("#")), end)
    entries = [(i, nfc(m.group("target"))) for i in range(start, end) for m in [pattern.match(lines[i])] if m]
    in_order = [t for _, t in entries] == sorted(t for _, t in entries)
    later = [i for i, target in entries if target > key] if in_order else []
    if later:
        at = later[0]
    elif entries:
        at = entries[-1][0] + 1
    else:  # first entry: after the last text in the block, with a blank line before it
        at = end
        while at > start and not lines[at - 1].strip():
            at -= 1
        if at > 0 and lines[at - 1].strip():
            lines.insert(at, "")
            at += 1
    lines.insert(at, line)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main(argv):
    mirrored = "--write-once" not in argv
    today = next((a.split("=", 1)[1] for a in argv if a.startswith("--today=")), None)
    argv = [a for a in argv if not a.startswith("--")]
    if len(argv) < 3 or argv[1] not in ("check", "stats", "show", "fix"):
        print(__doc__.strip())
        return 2
    store = Store(argv[2], today)
    cmd = argv[1]
    if cmd == "check":
        problems = store.check(mirrored)
        for level, where, line_no, msg in problems:
            loc = "%s:%d" % (where, line_no) if line_no else where
            print("%-7s %s  %s" % (level, loc, msg))
        errors = sum(1 for p in problems if p[0] == "error")
        warnings = sum(1 for p in problems if p[0] == "warning")
        notes = len(problems) - errors - warnings
        print("%d errors, %d warnings, %d entities%s" % (errors, warnings, len(store.nodes),
                                                       ", %d notes" % notes if notes else ""))
        return 1 if errors else 0
    if cmd == "stats":
        # A <-> link has a line in each file but is one relationship.
        edges = [e for e in store.edges() if e[3].arrow != "<->" or e[0] <= e[2]]
        print("entities: %d" % len(store.nodes))
        print("relationships: %d (%d current)" % (len(edges), sum(1 for e in edges if e[3].current)))
        print("properties: %d" % sum(1 for n in store.nodes.values() for f in n.facts if f.kind == "prop"))
        by_rel = defaultdict(int)
        for e in edges:
            by_rel[e[1]] += 1
        for rel, n in sorted(by_rel.items()):
            print("  %-14s %d" % (rel, n))
        return 0
    if cmd == "show":
        node = store.nodes.get(nfc(argv[3]))
        if not node:
            print("no such entity: %s" % argv[3])
            return 1
        print("# %s  (%s)" % (node.title, node.id))
        for r, d, f in store.out(node.id, current=False):
            print("  %s%s %s %s %s" % ("(ended) " if f.ended else "", r, f.arrow, d, render_details(f.details)))
        for r, s, f in store.into(node.id, current=False):
            if f.arrow != "<->":
                print("  %s%s <- %s %s" % ("(ended) " if f.ended else "", r, s, render_details(f.details)))
        return 0
    if cmd == "fix":
        for c in store.fix(mirrored):
            print("added  " + c)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
