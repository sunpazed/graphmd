#!/usr/bin/env python3
"""Answer the test questions two ways and compare the answers, the reads and the cost.

  uv run --with tiktoken python tests/bench_query.py <work-dir> [--small-only]

Both ways answer from the same graphmd store, and every answer is checked against
the answer computed from the world data (tests/questions.py).

  basic  Only the four basic actions of the spec: open a file, list a folder. The solver follows
         the README rules: derive a key and open it, fall back to the index, follow -> and <- lines.
         Cost: tokens of every file opened (each file counted once; the agent keeps what it read).
  app    Only the commands of tools/graphmd.py (show, query). The solver sends commands the way
         an agent would, reads the printed lines and decides what to ask next.
         Cost: tokens of each command and of what it printed, and the time taken.
         Run twice: one step at a time, and with --transitive, --within and several keys after --to.

The solvers are scripts, not language models. They show that the format and the rules are enough to
answer every question by either means, and what each way costs. They do not show that a model reads
the rules correctly; the agent tests do that.
"""

import os
import re
import subprocess
import sys
import time
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TOOL = os.path.join(HERE, "..", "tools", "graphmd.py")
import build  # noqa: E402
import questions  # noqa: E402
import scale  # noqa: E402
import world  # noqa: E402
from world import E, N, TODAY  # noqa: E402

questions.t = lambda nid: build.key(nid)   # answers are compared as keys, not names
Q = {q["id"]: q for q in questions.QUESTIONS}

try:
    import tiktoken
    _enc = tiktoken.get_encoding("o200k_base")
    tokens = lambda text: len(_enc.encode(text))  # noqa: E731
except ImportError:  # about four characters to a token
    tokens = lambda text: len(text) // 4  # noqa: E731


def names(keys):
    return ", ".join(sorted(keys))


def slug(name):
    out = []
    for ch in unicodedata.normalize("NFC", name).lower():
        if ch == "-" or ch in " _./\\:*?\"<>|":
            out.append("-")
        elif unicodedata.category(ch)[0] not in "PS":
            out.append(ch)
    return re.sub(r"-+", "-", "".join(out)).strip("-")


# ---------------------------------------------------------------- facts, read from lines

EDGE = re.compile(r"^- (~~)?(\S+) (->|<-|<->) \[\[([^\]]+)\]\](~~)?(?: \((.*)\))?$")
PROP = re.compile(r"^- (~~)?([^\s:\[]+): (.*?)(~~)?(?: \(([^()]*)\))?$")
CONT = re.compile(r"^- \[\[([^\]]+)\]\]$")


def span(details):
    """(first day, last day) from the text in brackets; None where unknown or open."""
    for part in (details or "").split(", "):
        m = re.match(r"^(\d{4}[\d-]*)?/(\d{4}[\d-]*|\.\.)?$", part)
        if m:
            return m.group(1), (m.group(2) if m.group(2) != ".." else None)
        if re.match(r"^\d{4}[\d-]*$", part):
            return part, part
    return None, None


def last_day(d):
    if d and len(d) == 7:
        y, m = int(d[:4]), int(d[5:])
        import datetime
        return (datetime.date(y + (m == 12), m % 12 + 1, 1) - datetime.timedelta(days=1)).isoformat()
    return d + "-12-31" if d and len(d) == 4 else d


def first_day(d):
    return d + "-01-01"[len(d) - 4:] if d and len(d) < 10 else d


class Fact:
    def __init__(self, line):
        m = EDGE.match(line)
        self.edge = bool(m)
        if m:
            self.ended, self.rel, self.arrow, self.other, _, det = m.groups()
            self.ended = bool(self.ended)
            self.value = None
        else:
            m = PROP.match(line)
            if not m:
                self.rel = None
                return
            self.ended, self.rel, self.value, _, det = m.groups()
            self.ended = bool(self.ended)
            self.arrow = self.other = None
        self.wrong = bool(det and "!" in det)
        self.start, self.end = span(det.split(" !")[0] if det else None)

    def holds(self, day=None):
        """True now (day None), or on the day. A struck-out fact with no dates cannot be placed."""
        if self.wrong:
            return False
        if day is None:
            return not self.ended
        if self.start is None and self.end is None:
            return not self.ended
        if self.start and day < first_day(self.start):
            return False
        return not (self.end and day > last_day(self.end))


# ---------------------------------------------------------------- the basic tools

class Basic:
    """Opens files and lists folders. Reads the README first, as the AGENTS.md of a store says."""

    def __init__(self, root):
        self.root, self.files, self.cache, self.n_tokens, self.lists = root, [], {}, 0, 0
        self.read("README.md")

    def read(self, rel):
        if rel not in self.cache:
            with open(os.path.join(self.root, rel), encoding="utf-8") as fh:
                text = fh.read()
            self.cache[rel] = text.split("\n")
            self.files.append(rel)
            self.n_tokens += tokens(text)
        return self.cache[rel]

    def exists(self, rel):
        return os.path.exists(os.path.join(self.root, rel))

    def listing(self, folder):
        self.lists += 1
        return sorted(f[:-3] for f in os.listdir(os.path.join(self.root, folder))
                      if f.endswith(".md") and not f.startswith("_") and "." not in f[:-3])

    # --- finding an entity: derive the key and open it; otherwise use the index, alternative names included
    def index_entries(self, folder):
        """(names, key) for each entry of the index files that cover a type."""
        files = ["README.md"]
        if self.exists(folder + "/_index.md"):
            files = [folder + "/_index.md"]
        out, seen = [], set()
        while files:
            lines = self.read(files.pop())
            for line in lines:
                m = re.match(r"^- \[\[([^\]]+)\]\] (.*?)(?:: .*)?$", line)
                if m and m.group(1).startswith(folder + "/"):
                    out.append(([x.strip() for x in m.group(2).split(" = ")], m.group(1)))
                m = re.match(r"^- (.+?) = \[\[([^\]]+)\]\]$", line)
                if m and m.group(2).startswith(folder + "/"):
                    out.append(([m.group(1)], m.group(2)))
        return out

    def resolve(self, name, folder):
        key = "%s/%s" % (folder, slug(name))
        if self.exists(key + ".md"):
            return key
        want = name.casefold()
        entries = self.index_entries(folder)
        hit = sorted({k for ns, k in entries if want in [n.casefold() for n in ns]})
        if not hit:  # a part of a split index holds the titles
            parts = [l for l in self.read(folder + "/_index.md") if re.match(r"^- `[^`]+_index-\d+\.md`", l)] \
                if self.exists(folder + "/_index.md") else []
            for p in parts:
                for line in self.read(re.match(r"^- `([^`]+)`", p).group(1)):
                    m = re.match(r"^- \[\[([^\]]+)\]\] (.*?)(?:: .*)?$", line)
                    if m and want in [x.strip().casefold() for x in m.group(2).split(" = ")]:
                        hit.append(m.group(1))
                if hit:
                    break
        if len(hit) != 1:
            raise LookupError("%s: %s" % (name, hit))
        return hit[0]

    # --- reading an entity
    def facts(self, key):
        lines, out = self.read(key + ".md"), []
        for line in lines:
            if line.startswith("## "):
                break
            if line.startswith("- "):
                c = CONT.match(line)
                if c:
                    out += self.facts_of_file(c.group(1))
                else:
                    f = Fact(line)
                    if f.rel:
                        out.append(f)
        return out

    def facts_of_file(self, key):
        return [f for f in (Fact(l) for l in self.read(key + ".md") if l.startswith("- ")) if f.rel]

    def out(self, key, rel, day=None, every=False):
        return [(f.other, f) for f in self.facts(key) if f.edge and f.rel == rel and f.arrow in ("->", "<->")
                and (every or f.holds(day)) and not f.wrong]

    def into(self, key, rel, day=None, every=False):
        return [(f.other, f) for f in self.facts(key) if f.edge and f.rel == rel and f.arrow == "<-"
                and (every or f.holds(day)) and not f.wrong]

    def prop(self, key, name):
        return [f.value for f in self.facts(key) if not f.edge and f.rel == name and f.holds()]

    def cost(self):
        return dict(calls=len(self.files) + self.lists, tokens=self.n_tokens, seconds=0.0)


# ---------------------------------------------------------------- the app

class App:
    def __init__(self, root):
        self.root, self.calls, self.n_tokens, self.seconds = root, 0, 0, 0.0

    def run(self, *args):
        cmd = [sys.executable, TOOL] + [a for a in args[:1]] + [self.root] + list(args[1:]) + ["--today=" + TODAY]
        start = time.time()
        done = subprocess.run(cmd, capture_output=True, text=True)
        self.seconds += time.time() - start
        self.calls += 1
        self.n_tokens += tokens(" ".join(args)) + tokens(done.stdout)
        return done.stdout.splitlines()

    def query(self, *flags):
        """Keys, one per line of output that is not a matched fact."""
        return [l.split("  ")[0] for l in self.run("query", *flags) if l and not l.startswith(" ")]

    def why(self, *flags):
        """(key, [matched facts]) for each entity found."""
        out = []
        for l in self.run("query", *flags, "--why"):
            if l.startswith("    "):
                out[-1][1].append(Fact(l.strip()))
            elif l:
                out.append((l.split("  ")[0], []))
        return out

    def show(self, ref):
        """Relationship lines of one entity: (is_out, fact)."""
        rows = []
        for l in self.run("show", ref):
            m = re.match(r"^  (\(ended\) )?(\S+) (->|<-|<->) (\S+)\s*(.*)$", l)
            if m:
                text = "- %s%s %s [[%s]]%s%s" % ("~~" if m.group(1) else "", m.group(2), m.group(3), m.group(4),
                                                  "~~" if m.group(1) else "", " (%s)" % m.group(5) if m.group(5) else "")
                rows.append(Fact(text))
        return rows

    def cost(self):
        return dict(calls=self.calls, tokens=self.n_tokens, seconds=self.seconds)


# ---------------------------------------------------------------- the questions, by basic tools

def basic_solvers(B):
    R = B.resolve

    def q1():
        rows = B.out(R("ETA model", "services"), "owned_by", every=True)
        old = [(d, f) for d, f in rows if f.ended]
        return "%s now; %s before, until %s" % (names(d for d, f in rows if not f.ended), names(d for d, f in old), old[0][1].end)

    def q2():
        return names(d for d, f in B.into(R("auth service", "services"), "depends_on"))

    def q3():
        return names(d for d, f in B.out(R("the gateway", "services"), "depends_on"))

    def q4():
        cmd = B.out("incidents/inc-2025-033", "commanded_by")[0][0]
        return names(d for d, f in B.out(cmd, "reports_to")) + " (commander: %s)" % cmd

    def closure_into(start, rel):
        seen, todo = set(), [start]
        while todo:
            for s, f in B.into(todo.pop(), rel):
                if s not in seen:
                    seen.add(s)
                    todo.append(s)
        return seen

    def q5():
        seen = closure_into(R("ledger database", "datastores"), "depends_on")
        facing = [s for s in seen if "yes" in B.prop(s, "customer_facing")]
        return names(facing) + " (all affected: %s)" % names(seen)

    def q6():
        p = R("Priya Natarajan", "people")
        return "%s; %s" % (names(d for d, f in B.out(p, "member_of", "2023-07-15")), names(d for d, f in B.out(p, "reports_to", "2023-07-15")))

    def q7():
        owned = [s for s, f in B.into(R("Payments team", "teams"), "owned_by") if s.startswith("services/")]
        incs = {i for s in owned for i, f in B.into(s, "affected")}
        return "%d: %s" % (len(incs), names(incs))

    def q8():
        start, goal = R("Okapi Pharma", "customers"), R("Fatima Zahra", "people")
        prev, frontier = {start: None}, [start]
        for _ in range(3):
            nxt = []
            for n in frontier:
                for f in B.facts(n):
                    if f.edge and f.holds() and f.other not in prev:
                        prev[f.other] = (n, f)
                        nxt.append(f.other)
                if goal in prev:
                    break
            frontier = nxt
            if goal in prev:
                break
        path, n = [], goal
        while prev.get(n):
            p, f = prev[n]
            path.append((p, f.rel, f.arrow, n))
            n = p
        return ("chain", list(reversed(path)))

    def q9():
        seen, todo = set(), [R("driver app backend", "services")]
        while todo:
            n = todo.pop()
            if not n.startswith("services/"):
                continue
            for d, f in B.out(n, "depends_on"):
                if d not in seen:
                    seen.add(d)
                    todo.append(d)
        return "yes" if "datastores/ledger-db" in seen else "no"

    def q10():
        new = B.into("decisions/adr-003", "supersedes")[0][0]
        return "%s; %s; %s" % (new, names(d for d, f in B.out(new, "decided_by")), B.prop(new, "date")[0])

    def q11():
        rows = B.out(R("Quayside Grocers", "customers"), "managed_by", every=True)
        return "%s now; %s before" % (names(d for d, f in rows if not f.ended), names(d for d, f in rows if f.ended))

    def q12():
        hits = []
        for p, f in B.into(R("Platform team", "teams"), "member_of"):
            incs = [d for d, f in B.out(p, "responded_to")] + [s for s, f in B.into(p, "commanded_by")]
            if any("sev1" in B.prop(i, "severity") for i in incs):
                hits.append(p)
        return names(hits)

    def h1():
        seen = closure_into(R("Mapwise", "vendors"), "depends_on")
        return names({c for s in seen for c, f in B.into(s, "uses")})

    def h2():
        rows = B.into(R("Customer Tools team", "teams"), "leads", every=True)
        return "; ".join("%s until %s" % (s, f.end) for s, f in rows if f.ended)

    def h3():
        p = R("Fatima Zahra", "people")
        projs = [d for d, f in B.out(p, "leads")] + [d for d, f in B.out(p, "works_on")]
        return "; ".join("%s: %s" % (j, names(d for d, f in B.out(j, "changes"))) for j in projs)

    def h4():
        return names(s for s, f in B.into(R("Grace Liu", "people"), "reports_to", every=True) if f.ended)

    def h5():
        out = []
        for v in B.listing("vendors"):
            out += ["%s %s" % (s, "vendors/" + v) for s, f in B.into("vendors/" + v, "caused_by")]
        return "; ".join(sorted(out))

    def h6():
        teams = set()
        for s, f in B.into(R("Event bus", "datastores"), "depends_on"):
            teams.update(d for d, f2 in B.out(s, "owned_by"))
        return names(teams)

    return {k: v for k, v in locals().items() if re.match(r"^[qh]\d+$", k)}


# ---------------------------------------------------------------- the questions, by the app

def app_solvers(A):
    def now(rows):
        return [f for f in rows if not f.ended]

    def out(ref, rel, every=False):
        return [(f.other, f) for f in A.show(ref) if f.rel == rel and f.arrow in ("->", "<->") and (every or not f.ended)]

    def closure_into(start, rel):
        seen, todo = set(), [start]
        while todo:
            for s in A.query("--rel", rel, "--to", todo.pop()):
                if s not in seen:
                    seen.add(s)
                    todo.append(s)
        return seen

    def q1():
        rows = out("ETA model", "owned_by", every=True)
        old = [(d, f) for d, f in rows if f.ended]
        return "%s now; %s before, until %s" % (names(d for d, f in rows if not f.ended), names(d for d, f in old), old[0][1].end)

    def q2():
        return names(A.query("--rel", "depends_on", "--to", "auth service"))

    def q3():
        return names(A.query("--rel", "depends_on", "--from", "the gateway"))

    def q4():
        cmd = A.query("--rel", "commanded_by", "--from", "incidents/inc-2025-033")[0]
        return names(A.query("--rel", "reports_to", "--from", cmd)) + " (commander: %s)" % cmd

    def q5():
        seen = closure_into("ledger database", "depends_on")
        facing = set(A.query("--type", "services", "--prop", "customer_facing=yes")) & seen
        return names(facing) + " (all affected: %s)" % names(seen)

    def q6():
        return "%s; %s" % (names(A.query("--rel", "member_of", "--from", "Priya Natarajan", "--on", "2023-07-15")),
                           names(A.query("--rel", "reports_to", "--from", "Priya Natarajan", "--on", "2023-07-15")))

    def q7():
        owned = A.query("--rel", "owned_by", "--to", "Payments team", "--type", "services")
        incs = {i for s in owned for i in A.query("--rel", "affected", "--to", s)}
        return "%d: %s" % (len(incs), names(incs))

    def q8():
        start, goal = "customers/okapi-pharma", "people/fatima-zahra"
        prev, frontier = {start: None}, [start]
        for _ in range(3):
            nxt = []
            for n in frontier:
                for f in A.show(n):
                    if not f.ended and f.other not in prev:
                        prev[f.other] = (n, f)
                        nxt.append(f.other)
                if goal in prev:
                    break
            frontier = nxt
            if goal in prev:
                break
        path, n = [], goal
        while prev.get(n):
            p, f = prev[n]
            path.append((p, f.rel, f.arrow, n))
            n = p
        return ("chain", list(reversed(path)))

    def q9():
        seen, todo = set(), ["services/driver-app-backend"]
        while todo:
            n = todo.pop()
            if not n.startswith("services/"):
                continue
            for d in A.query("--rel", "depends_on", "--from", n):
                if d not in seen:
                    seen.add(d)
                    todo.append(d)
        return "yes" if "datastores/ledger-db" in seen else "no"

    def q10():
        new = A.query("--rel", "supersedes", "--to", "decisions/adr-003")[0]
        date = [f.value for k, fs in A.why("--name", new, "--prop", "date") for f in fs][0]
        return "%s; %s; %s" % (new, names(A.query("--rel", "decided_by", "--from", new)), date)

    def q11():
        rows = out("Quayside Grocers", "managed_by", every=True)
        return "%s now; %s before" % (names(d for d, f in rows if not f.ended), names(d for d, f in rows if f.ended))

    def q12():
        members = set(A.query("--rel", "member_of", "--to", "Platform team"))
        hits = set()
        for inc in A.query("--type", "incidents", "--prop", "severity=sev1"):
            for f in A.show(inc):
                if f.rel in ("commanded_by", "responded_to") and not f.ended:
                    hits.add(f.other)
        return names(members & hits)

    def h1():
        seen = closure_into("Mapwise", "depends_on")
        return names({c for s in seen for c in A.query("--rel", "uses", "--to", s)})

    def h2():
        rows = [f for f in A.show("Customer Tools team") if f.rel == "leads" and f.arrow == "<-"]
        return "; ".join("%s until %s" % (f.other, f.end) for f in rows if f.ended)

    def h3():
        projs = []
        for rel in ("leads", "works_on"):
            projs += A.query("--rel", rel, "--from", "Fatima Zahra")
        return "; ".join("%s: %s" % (j, names(A.query("--rel", "changes", "--from", j))) for j in projs)

    def h4():
        return names(f.other for f in A.show("Grace Liu") if f.rel == "reports_to" and f.arrow == "<-" and f.ended)

    def h5():
        out = []
        for v in A.query("--type", "vendors"):
            out += ["%s %s" % (s, v) for s in A.query("--rel", "caused_by", "--to", v)]
        return "; ".join(sorted(out))

    def h6():
        teams = set()
        for s in A.query("--rel", "depends_on", "--to", "Event bus"):
            teams.update(A.query("--rel", "owned_by", "--from", s))
        return names(teams)

    return {k: v for k, v in locals().items() if re.match(r"^[qh]\d+$", k)}


def app_solvers_more(A):
    """The same questions with --transitive, --within and several keys after --to and --from."""
    solvers = app_solvers(A)
    csv = lambda keys: ",".join(sorted(keys))  # noqa: E731

    def q5():
        seen = set(A.query("--rel", "depends_on", "--to", "ledger database", "--transitive"))
        facing = A.query("--within", csv(seen), "--prop", "customer_facing=yes") if seen else []
        return names(facing) + " (all affected: %s)" % names(seen)

    def q7():
        owned = A.query("--rel", "owned_by", "--to", "Payments team", "--type", "services")
        incs = set(A.query("--rel", "affected", "--to", csv(owned))) if owned else set()
        return "%d: %s" % (len(incs), names(incs))

    def q9():
        reached = A.query("--rel", "depends_on", "--from", "services/driver-app-backend", "--transitive")
        return "yes" if "datastores/ledger-db" in reached else "no"

    def h1():
        seen = set(A.query("--rel", "depends_on", "--to", "Mapwise", "--transitive"))
        return names(A.query("--rel", "uses", "--to", csv(seen))) if seen else ""

    def h6():
        services = A.query("--rel", "depends_on", "--to", "Event bus")
        return names(A.query("--rel", "owned_by", "--from", csv(services))) if services else ""

    solvers.update(q5=q5, q7=q7, q9=q9, h1=h1, h6=h6)
    return solvers


# ---------------------------------------------------------------- the run

def valid_chain(path):
    """Every step is a current relationship in the world, the chain joins Okapi Pharma to Fatima Zahra, and it has at most 3 steps."""
    if not path or len(path) > 3 or path[0][0] != "customers/okapi-pharma" or path[-1][3] != "people/fatima-zahra":
        return False
    for a, rel, arrow, b in path:
        s, d = (a, b) if arrow in ("->", "<->") else (b, a)
        if not any(x == s and r == rel and y == d and u is None for x, r, y, f, u in E):
            return False
    return True


def run(root, expected):
    rows = []
    for ident in sorted(Q, key=lambda i: (i[0] != "Q", int(i[1:]))):
        row = dict(id=ident)
        for label, make, solvers in (("basic", Basic, basic_solvers), ("app", App, app_solvers),
                                     ("more", App, app_solvers_more)):
            tool = make(root)
            try:
                got = solvers(tool)[ident.lower()]()
                ok = valid_chain(got[1]) if isinstance(got, tuple) else got == expected[ident]
                row[label] = dict(ok=ok, got=got, **tool.cost())
            except Exception as err:  # a question the way of working cannot answer
                row[label] = dict(ok=False, got="%s: %s" % (type(err).__name__, err), **tool.cost())
        rows.append(row)
    return rows


def report(title, rows):
    print("\n%s" % title)
    print("  %-4s | %-18s | %-28s | %-28s" % ("", "basic tools", "app, one step at a time", "app, with the new options"))
    print("  %-4s | %-3s %5s %8s | %-3s %5s %8s %7s | %-3s %5s %8s %7s" % (
        "q", "ok", "files", "tokens", "ok", "calls", "tokens", "seconds", "ok", "calls", "tokens", "seconds"))
    for r in rows:
        b, a, m = r["basic"], r["app"], r["more"]
        print("  %-4s | %-3s %5d %8d | %-3s %5d %8d %7.2f | %-3s %5d %8d %7.2f" % (
            r["id"], "yes" if b["ok"] else "NO", b["calls"], b["tokens"], "yes" if a["ok"] else "NO", a["calls"], a["tokens"],
            a["seconds"], "yes" if m["ok"] else "NO", m["calls"], m["tokens"], m["seconds"]))
    med = lambda k, w: sorted(r[w][k] for r in rows)[len(rows) // 2]  # noqa: E731
    ok = lambda w: "%d/%d" % (sum(r[w]["ok"] for r in rows), len(rows))  # noqa: E731
    print("  %-4s | %-3s %5d %8d | %-3s %5d %8d %7.2f | %-3s %5d %8d %7.2f" % (
        "med", ok("basic"), med("calls", "basic"), med("tokens", "basic"), ok("app"), med("calls", "app"), med("tokens", "app"),
        med("seconds", "app"), ok("more"), med("calls", "more"), med("tokens", "more"), med("seconds", "more")))
    tot = lambda k, w: sum(r[w][k] for r in rows)  # noqa: E731
    print("  %-4s | %-3s %5d %8d | %-3s %5d %8d %7.2f | %-3s %5d %8d %7.2f" % (
        "sum", "", tot("calls", "basic"), tot("tokens", "basic"), "", tot("calls", "app"), tot("tokens", "app"),
        tot("seconds", "app"), "", tot("calls", "more"), tot("tokens", "more"), tot("seconds", "more")))
    for r in rows:
        for label in ("basic", "app", "more"):
            if not r[label]["ok"]:
                print("  FAIL %s %s: %s" % (r["id"], label, r[label]["got"]))


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip())
        return 2
    out = os.path.abspath(sys.argv[1])
    expected = {ident: q["solve"](questions.Walk()) for ident, q in Q.items()}
    build.SPLIT_INDEX = False
    small = build.build(os.path.join(out, "small"), ["gm"])["gm"]
    report("%d things, %d relationships; index in the README" % (len(N), len(E)), run(small, expected))
    if "--small-only" not in sys.argv:
        scale.grow(25)
        build.SPLIT_INDEX = True
        large = build.build(os.path.join(out, "large"), ["gm"])["gm"]
        report("%d things, %d relationships; index split by type" % (len(N), len(E)), run(large, expected))
    return 0


if __name__ == "__main__":
    sys.exit(main())
