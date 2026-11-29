"""Join the facts of all translation units and pair frees with later uses.

Terms used throughout:

value     an SSA pointer value of one function, named by its number.
base      the value a pointer is computed from by field and element
          arithmetic. Dereferencing a pointer uses the object of its base.
desc      a description of a value as (root, path). The root is a parameter,
          a global, a local or an opaque value. The path lists field steps,
          element steps and loads. A path that ends in a load describes the
          pointer stored in a location.
fact      a free or a use at one position of a function. A fact comes from
          the function's own code or, through a summary, from a callee.
summary   what a function does to its parameters and to globals, as seen by
          its callers: which described pointers it frees, which it
          dereferences, whether it returns a freed pointer, and which
          locations it always overwrites.
kill      a store that overwrites a location. The pointer the location held
          before is no longer reachable through it.

The analysis runs in four steps: find the functions that never return,
summarise what every function always overwrites, summarise what it frees and
dereferences, and pair the free facts with the use facts of every function.
"""

import collections
import json
import os

from libc_model import ALL, DEALLOCATORS, LIBC_DEREF

MAX_PATH = 4       # longest description path that is kept
MAX_ORIGINS = 32   # leaf sites remembered per summary entry
MAX_SOURCES = 64   # values followed backwards through phi nodes
LOAD = "*"
ELEMENT = "[]"
DEREF_KINDS = ("load", "store", "libc", "callee")
NOT_HEAP = ("alloca", "glob", "null", "func")
# Calls that overwrite the whole object their first argument points to.
WIPERS = ("memset", "memcpy", "memmove", "bzero")

# A fact names a position, the value freed or used if there is one, and its
# description. The origins map each leaf site to the summary entry it came
# through. An alias fact describes a free by a location the value was stored
# in.
FreeFact = collections.namedtuple(
    "FreeFact", "pos vid desc must origins alias", defaults=(False,))
UseFact = collections.namedtuple("UseFact", "pos vid desc kind origins")


class Options:
    """Switches of the frontend.

    The first five are pruning rules and are on by default. The last four
    widen the search and are off by default.
    """

    def __init__(self, **overrides):
        self.noreturn = True   # propagate noreturn over the call graph
        self.kill = True       # a store to the location ends a location pair
        self.temporal = True   # the use must be reachable from the free
        self.redefine = True   # running a definition again ends its taint
        self.externs = True    # unknown external callees use their arguments
        self.indirect = False  # resolve indirect calls by signature
        self.elements = False  # treat all elements of an array as one
        self.realloc = False   # realloc may free its argument
        self.cursors = False   # a freed cursor frees what it was loaded from
        for name, value in overrides.items():
            if not hasattr(self, name):
                raise ValueError("unknown option: " + name)
            setattr(self, name, value)


class Reach:
    """The positions that control can reach after a start position."""

    __slots__ = ("first", "top", "done")

    def __init__(self, first):
        self.first = first  # (block, start index, last reachable index)
        self.top = {}       # block entered from its start -> last index
        self.done = set()   # blocks whose end is reached

    def contains(self, pos):
        block, index = pos
        if block in self.top and index <= self.top[block]:
            return True
        return block == self.first[0] and \
            self.first[1] < index <= self.first[2]


class Everywhere:
    """Stands in for Reach when the temporal check is switched off."""

    def __init__(self, blocks):
        self.done = set(range(blocks))

    def contains(self, pos):
        return True


class Summary:
    """What a function does to its parameters and to globals."""

    __slots__ = ("frees", "derefs", "ret_freed", "kills", "wipes")

    def __init__(self):
        self.frees = {}        # desc -> [must, {origin: (line, link)}]
        self.derefs = {}       # desc -> [False, {origin: (line, link)}]
        self.ret_freed = None  # [must, {origin: (line, link)}]
        self.kills = set()     # descs overwritten on every returning path
        self.wipes = set()     # addresses wiped on every returning path

    def size(self):
        entries = list(self.frees.values()) + list(self.derefs.values())
        if self.ret_freed:
            entries.append(self.ret_freed)
        return (len(entries), sum(len(entry[1]) for entry in entries),
                sum(1 for entry in entries if entry[0]))


class Func:
    """One function definition with indexes over its facts."""

    def __init__(self, module, raw, strip_prefix):
        self.module = module
        self.name = raw["name"]
        self.internal = raw["internal"]
        self.addr_taken = raw["addr_taken"]
        self.sig = raw["sig"]
        self.key = module + "::" + self.name if self.internal else self.name
        path = raw.get("file", "?")
        if not os.path.isabs(path):
            path = os.path.join(raw.get("dir", ""), path)
        path = os.path.normpath(path)
        self.file = path[len(strip_prefix):] \
            if path.startswith(strip_prefix) else path
        self.line = raw.get("line", 0)
        self.blocks = raw["blocks"]
        self.vals = raw["vals"]
        self.summary = Summary()
        self.cut = {}
        self.callee_kills = {}
        self.callee_wipes = []
        self._base = {}
        self._desc = {}
        self._index()

    def _index(self):
        self.def_pos = {}     # value defined by an event -> its position
        self.phi_block = {}   # phi value -> its block
        self.phi_inputs = {}  # phi value -> bases of its incoming values
        self._sources = {}
        self.phi_users = collections.defaultdict(list)
        self.sel_users = collections.defaultdict(list)
        self.calls = []
        self.rets = []
        self.kills = collections.defaultdict(list)
        self.stored_in = collections.defaultdict(list)
        self.wipes = []       # (position, address) of memset-like calls
        self.own_uses = []
        for block_id, block in enumerate(self.blocks):
            for result, incoming in block.get("phis", ()):
                self.phi_block[result] = block_id
                self.phi_inputs[result] = [self.base(value)
                                           for value, _ in incoming]
                for value, pred in incoming:
                    self.phi_users[self.base(value)].append(
                        (block_id, result, pred))
            for index, event in enumerate(block["ev"]):
                pos = (block_id, index)
                kind, line = event[0], event[1]
                if kind == "c":
                    self.calls.append((pos, event))
                    if event[5] != -1:
                        self.def_pos[event[5]] = pos
                    if event[3] in WIPERS and event[4][0] != -1:
                        self.wipes.append((pos, self.desc(event[4][0])))
                elif kind == "l":
                    self._add_own_use(pos, line, event[3], "load")
                    if event[4] != -1:
                        self.def_pos[event[4]] = pos
                elif kind == "s":
                    self._add_own_use(pos, line, event[3], "store")
                    root, path = self.desc(event[3])
                    location = (root, path + (LOAD,))
                    self.kills[location].append(pos)
                    if event[4] != -1 and root[0] not in ("N", "F") \
                            and len(location[1]) <= MAX_PATH:
                        self.stored_in[self.base(event[4])].append(
                            (pos, location))
                elif kind == "r":
                    value = event[3]
                    self.rets.append(
                        (pos, self.base(value) if value != -1 else -1))
                elif kind == "x":
                    result = event[3]
                    self.def_pos[result] = pos
                    for operand in self.vals[result][1:3]:
                        self.sel_users[self.base(operand)].append(
                            (pos, result))

    def _add_own_use(self, pos, line, pointer, kind):
        base = self.base(pointer)
        if self.vals[base][0] not in NOT_HEAP:
            origin = (self.file, line, self.name)
            self.own_uses.append(
                UseFact(pos, base, self.desc(base), kind, {origin: None}))

    def base(self, vid):
        """Strip field and element arithmetic and casts from a pointer."""
        start = vid
        if start in self._base:
            return self._base[start]
        while self.vals[vid][0] in ("gep", "cast"):
            vid = self.vals[vid][1]
        self._base[start] = vid
        return vid

    def sources(self, vid):
        """Return the values a pointer may come from through phi and select
        nodes, itself included."""
        result = self._sources.get(vid)
        if result is None:
            seen, work = {vid}, [vid]
            while work and len(seen) < MAX_SOURCES:
                value = work.pop()
                kind = self.vals[value][0]
                if kind == "phi":
                    inputs = self.phi_inputs.get(value, ())
                elif kind == "sel":
                    inputs = [self.base(operand)
                              for operand in self.vals[value][1:3]]
                else:
                    continue
                for operand in inputs:
                    if operand not in seen:
                        seen.add(operand)
                        work.append(operand)
            result = self._sources[vid] = tuple(sorted(seen))
        return result

    def desc(self, vid):
        result = self._desc.get(vid)
        if result is None:
            result = self._desc[vid] = self._describe(vid)
        return result

    def _describe(self, vid):
        value = self.vals[vid]
        kind = value[0]
        if kind == "arg":
            return (("P", value[1]), ())
        if kind == "glob":
            name = self.module + "::" + value[1] if value[2] else value[1]
            return (("G", name), ())
        if kind == "alloca":
            return (("L", vid), ())
        if kind == "null":
            return (("N", 0), ())
        if kind == "func":
            return (("F", value[1]), ())
        if kind == "cast":
            return self.desc(value[1])
        if kind == "gep":
            root, path = self.desc(value[1])
            path += tuple(
                ELEMENT if not name and field == -1 else ("f", name, field)
                for name, field in value[2])
        elif kind == "load":
            root, path = self.desc(value[1])
            path += (LOAD,)
        else:
            return (("V", vid), ())
        if len(path) > MAX_PATH:
            return (("V", vid), ())
        return (root, path)

    def _scan(self, block, start, stops):
        """Return the last reachable index from start and whether the block
        end is reached."""
        last = len(self.blocks[block]["ev"]) - 1
        completed = True
        cut = self.cut.get(block)
        if cut is not None:
            if cut < start:
                return start - 1, False
            last, completed = cut, False
        for index in stops.get(block, ()):
            if start <= index <= last:
                return index, False
        return last, completed

    def flow(self, start, blockers=(), blocked_entries=(), removed=()):
        """Compute the positions reachable after `start`.

        A position in `blockers` is reachable but ends the path. A block in
        `blocked_entries` cannot be entered. An edge in `removed`, given as
        (block, successor index), is not followed.
        """
        stops = collections.defaultdict(list)
        for block, index in blockers:
            stops[block].append(index)
        for indexes in stops.values():
            indexes.sort()
        block, index = start
        last, completed = self._scan(block, index + 1, stops)
        reach = Reach((block, index, last))
        work = [block] if completed else []
        while work:
            block = work.pop()
            reach.done.add(block)
            for number, succ in enumerate(self.blocks[block]["s"]):
                if (block, number) in removed or succ in blocked_entries \
                        or succ in reach.top:
                    continue
                last, completed = self._scan(succ, 0, stops)
                reach.top[succ] = last
                if completed:
                    work.append(succ)
        return reach


class Program:
    """All functions of one program and the analysis over them."""

    def __init__(self, fact_files, options=None, strip_prefix=""):
        self.options = options or Options()
        self.funcs = {}
        self.by_name = collections.defaultdict(list)
        self.by_module = {}
        self.by_sig = collections.defaultdict(list)
        self.declared_noreturn = set()
        self.declared = set()
        for path in fact_files:
            with open(path) as handle:
                data = json.load(handle)
            for raw in data["functions"]:
                self._add_function(path, raw, strip_prefix)
        self.noreturn = set()
        self._compute_noreturn()
        self._compute_summaries()

    def _add_function(self, module, raw, strip_prefix):
        name = raw["name"]
        if not raw["defined"]:
            self.declared.add(name)
            if raw["noreturn"]:
                self.declared_noreturn.add(name)
            return
        func = Func(module, raw, strip_prefix)
        func.attr_noreturn = raw["noreturn"]
        if func.internal:
            self.by_module[(module, name)] = func
        else:
            if name in self.funcs:  # same name defined in two programs
                func.key = name + "@" + module
            self.by_name[name].append(func)
        self.funcs[func.key] = func
        if func.addr_taken:
            self.by_sig[func.sig].append(func)

    def targets(self, func, event):
        """Return the definitions a call may reach."""
        name = event[3]
        if name is None:
            if not self.options.indirect:
                return []
            return self.by_sig.get(event[7], [])
        local = self.by_module.get((func.module, name))
        return [local] if local else self.by_name.get(name, [])

    # --- noreturn ---------------------------------------------------------

    def _call_never_returns(self, func, event):
        targets = self.targets(func, event)
        if targets:
            return all(target.key in self.noreturn for target in targets)
        return event[3] in self.declared_noreturn

    def _set_cuts(self, func):
        func.cut = {}
        for pos, event in func.calls:
            if pos[0] not in func.cut and \
                    self._call_never_returns(func, event):
                func.cut[pos[0]] = pos[1]

    def _returns(self, func):
        reach = func.flow((0, -1))
        return any(reach.contains(pos) for pos, _ in func.rets)

    def _compute_noreturn(self):
        """Find the functions that cannot return, to a fixed point."""
        if not self.options.noreturn:
            return
        self.noreturn = {func.key for func in self.funcs.values()
                         if func.attr_noreturn}
        changed = True
        while changed:
            changed = False
            for func in self.funcs.values():
                if func.key in self.noreturn:
                    continue
                self._set_cuts(func)
                if not self._returns(func):
                    self.noreturn.add(func.key)
                    changed = True
        for func in self.funcs.values():
            self._set_cuts(func)

    # --- facts --------------------------------------------------------------

    def _reach(self, func, start, blockers=(), blocked_entries=()):
        if not self.options.temporal:
            return Everywhere(len(func.blocks))
        return func.flow(start, blockers, blocked_entries)

    def _translate(self, func, args, callee_desc):
        """Express a callee description in terms of the caller."""
        root, path = callee_desc
        if root[0] == "G":
            return None, callee_desc
        index = root[1]
        if index >= len(args) or args[index] == -1:
            return None
        arg = args[index]
        if not path:
            base = func.base(arg)
            if func.vals[base][0] in NOT_HEAP:
                return None
            return base, func.desc(base)
        arg_root, arg_path = func.desc(arg)
        if arg_root[0] in ("N", "F") or len(arg_path + path) > MAX_PATH:
            return None
        return None, (arg_root, arg_path + path)

    def collect(self, func):
        """List the free facts and the use facts of a function."""
        frees, uses = [], list(func.own_uses)
        for pos, event in func.calls:
            line, args, result = event[1], event[4], event[5]
            origin = (func.file, line, func.name)
            targets = self.targets(func, event)
            if not targets:
                self._collect_external(func, pos, event, origin, frees, uses)
                continue
            for target in targets:
                summary = target.summary
                for desc, (must, origins) in summary.frees.items():
                    local = self._translate(func, args, desc)
                    if not local:
                        continue
                    if must and len(targets) == 1:
                        # A wrapper that always frees its argument, such as
                        # zfree, is the free site itself.
                        frees.append(FreeFact(pos, local[0], local[1], True,
                                              {origin: None}))
                    else:
                        link = ("frees", target.key, desc)
                        frees.append(FreeFact(pos, local[0], local[1], False,
                                              dict.fromkeys(origins, link)))
                for desc, (_, origins) in summary.derefs.items():
                    freed = summary.frees.get(desc)
                    if freed and freed[0] and len(targets) == 1:
                        # What a free wrapper reads from the object it frees
                        # is part of the free, not a separate use.
                        continue
                    local = self._translate(func, args, desc)
                    if local:
                        link = ("derefs", target.key, desc)
                        uses.append(UseFact(pos, local[0], local[1], "callee",
                                            dict.fromkeys(origins, link)))
                if summary.ret_freed and result != -1:
                    must, origins = summary.ret_freed
                    link = ("ret_freed", target.key, None)
                    frees.append(FreeFact(
                        pos, result, func.desc(result),
                        must and len(targets) == 1,
                        dict.fromkeys(origins, link)))
        frees += self._stored_aliases(func, frees)
        return frees, uses

    def _stored_aliases(self, func, frees):
        """A freed value that was stored somewhere leaves that location
        dangling. Describe the free by the location as well."""
        aliases = []
        for fact in frees:
            if fact.vid is None:
                continue
            for store_pos, location in func.stored_in.get(fact.vid, ()):
                reach = self._reach(func, store_pos,
                                    self._kill_positions(func, location))
                if reach.contains(fact.pos):
                    aliases.append(FreeFact(fact.pos, None, location, False,
                                            fact.origins, True))
            if self.options.cursors:
                aliases += self._loaded_aliases(func, fact)
        return aliases

    def _loaded_aliases(self, func, fact):
        """A freed cursor that started from a pointer loaded from a location
        may free what that location still points to."""
        aliases = []
        for source in func.sources(fact.vid):
            location = func.desc(source)
            if source == fact.vid or not location[1] or \
                    location[1][-1] != LOAD or source not in func.def_pos:
                continue
            reach = self._reach(func, func.def_pos[source],
                                self._kill_positions(func, location))
            if reach.contains(fact.pos):
                aliases.append(FreeFact(fact.pos, None, location, False,
                                        fact.origins, True))
        return aliases

    def _kill_positions(self, func, desc):
        """Positions that overwrite the location a description loads from."""
        if not self.options.kill:
            return []
        root, path = desc
        positions = []
        # Overwriting any pointer loaded on the way re-points the rest of the
        # path, so every prefix that ends in a load counts.
        for index, step in enumerate(path):
            if step == LOAD:
                prefix = (root, path[:index + 1])
                positions += func.kills.get(prefix, ())
                positions += func.callee_kills.get(prefix, ())
        for pos, (wiped_root, wiped_path) in func.wipes + func.callee_wipes:
            if wiped_root == root and len(wiped_path) < len(path) and \
                    path[:len(wiped_path)] == wiped_path:
                positions.append(pos)
        return positions

    def _collect_external(self, func, pos, event, origin, frees, uses):
        name, args = event[3], event[4]
        if name is None:
            return
        if name in DEALLOCATORS:
            if args and args[0] != -1:
                base = func.base(args[0])
                if func.vals[base][0] not in NOT_HEAP:
                    frees.append(FreeFact(pos, base, func.desc(base), True,
                                          {origin: None}))
            return
        if name == "realloc" and self.options.realloc and args[0] != -1:
            base = func.base(args[0])
            if func.vals[base][0] not in NOT_HEAP:
                frees.append(FreeFact(pos, base, func.desc(base), False,
                                      {origin: None}))
        if name in LIBC_DEREF:
            wanted = LIBC_DEREF[name]
            indexes = range(len(args)) if wanted == ALL else wanted
            kind = "libc"
        elif self.options.externs:
            indexes, kind = range(len(args)), "extern"
        else:
            return
        for index in indexes:
            if index < len(args) and args[index] != -1:
                base = func.base(args[index])
                if func.vals[base][0] not in NOT_HEAP:
                    uses.append(UseFact(pos, base, func.desc(base), kind,
                                        {origin: None}))

    def _definition_blockers(self, func, vid):
        """Where a value is defined again, which gives it a new meaning."""
        if not self.options.redefine:
            return (), ()
        if vid in func.def_pos:
            return (func.def_pos[vid],), ()
        if vid in func.phi_block:
            return (), (func.phi_block[vid],)
        return (), ()

    def taint(self, func, vid, pos):
        """Follow a freed value through phi and select nodes.

        Returns {value: [Reach, ...]}: the values that hold the freed
        pointer and where each of them does.
        """
        regions = collections.defaultdict(list)
        seen = {(vid, pos)}
        work = [(vid, pos)]
        while work:
            value, start = work.pop()
            blockers, entries = self._definition_blockers(func, value)
            reach = self._reach(func, start, blockers, entries)
            regions[value].append(reach)
            for block, result, pred in func.phi_users.get(value, ()):
                # Entering the phi's block from pred carries the value.
                if pred in reach.done and (result, (block, -1)) not in seen:
                    seen.add((result, (block, -1)))
                    work.append((result, (block, -1)))
            for select_pos, result in func.sel_users.get(value, ()):
                if reach.contains(select_pos) and \
                        (result, select_pos) not in seen:
                    seen.add((result, select_pos))
                    work.append((result, select_pos))
        return regions

    def _location_reach(self, func, fact):
        """Where the location of a location-described free stays dangling."""
        root, _ = fact.desc
        blockers, entries = (), ()
        if root[0] == "V":
            blockers, entries = self._definition_blockers(func, root[1])
        blockers = tuple(blockers) + \
            tuple(self._kill_positions(func, fact.desc))
        return self._reach(func, fact.pos, blockers, entries)

    # --- summaries ----------------------------------------------------------

    def _must_free(self, func, index, frees):
        """Does every returning path free parameter `index`?

        Paths on which the parameter is null are not counted.
        """
        stops = [fact.pos for fact in frees if fact.must and fact.vid == index]
        if not stops:
            return False
        removed = {(block_id, block["nb"][1])
                   for block_id, block in enumerate(func.blocks)
                   if block.get("nb") and block["nb"][0] == index}
        reach = func.flow((0, -1), stops, (), removed)
        return not any(reach.contains(pos) and pos not in stops
                       for pos, _ in func.rets)

    @staticmethod
    def _merge(entry, must, line, origins):
        entry[0] = entry[0] or must
        for origin, link in origins.items():
            if len(entry[1]) >= MAX_ORIGINS:
                break
            entry[1].setdefault(origin, (line, link))

    def summarize(self, func):
        """Recompute the summary of a function. Returns True if it grew."""
        before = func.summary.size()
        summary = func.summary
        frees, uses = self.collect(func)
        exposed = {}
        for fact in uses:
            if fact.kind not in DEREF_KINDS:
                continue
            line = func.blocks[fact.pos[0]]["ev"][fact.pos[1]][1]
            for desc, source in self._use_descs(func, fact):
                if desc[0][0] in ("P", "G") and \
                        self._is_exposed(func, desc, source, fact, exposed):
                    self._merge(summary.derefs.setdefault(desc, [False, {}]),
                                False, line, fact.origins)
        for fact in frees:
            line = func.blocks[fact.pos[0]]["ev"][fact.pos[1]][1]
            if fact.vid is not None:
                self._summarize_returned(func, fact, line)
            root, path = fact.desc
            if root[0] not in ("P", "G"):
                continue
            # Export only a free after which the function returns with the
            # pointer still dangling.
            reach = self._location_reach(func, fact) if path \
                else self._reach(func, fact.pos)
            if not any(reach.contains(pos) for pos, _ in func.rets):
                continue
            must = not path and root[0] == "P" and \
                self._must_free(func, root[1], frees)
            self._merge(summary.frees.setdefault(fact.desc, [False, {}]),
                        must, line, fact.origins)
        return summary.size() != before

    @staticmethod
    def _use_descs(func, fact):
        """List (description, source value) for a use.

        The used pointer may have reached the use through phi nodes, for
        example a cursor that walks an array loaded from a field. Each value
        it may come from describes the use.
        """
        if fact.vid is None:
            return [(fact.desc, None)]
        return [(func.desc(source), source)
                for source in func.sources(fact.vid)]

    def _is_exposed(self, func, desc, source, fact, cache):
        """Can a use see the pointer its location held on entry?

        A use of a pointer loaded from a location is only the caller's
        concern if the load can happen before the function overwrites the
        location.
        """
        path = desc[1]
        if not path or path[-1] != LOAD:
            return True
        stops = self._kill_positions(func, desc)
        if not stops:
            return True
        if desc not in cache:
            cache[desc] = func.flow((0, -1), stops)
        loaded_at = func.def_pos.get(source, fact.pos)
        return cache[desc].contains(loaded_at)

    def _summarize_returned(self, func, fact, line):
        regions = self.taint(func, fact.vid, fact.pos)
        for pos, value in func.rets:
            if any(reach.contains(pos) for reach in regions.get(value, ())):
                if func.summary.ret_freed is None:
                    func.summary.ret_freed = [False, {}]
                self._merge(func.summary.ret_freed, fact.must, line,
                            fact.origins)
                return

    def _set_callee_kills(self, func):
        """Record the calls that overwrite a location or wipe an object."""
        func.callee_kills = collections.defaultdict(list)
        func.callee_wipes = []
        for pos, event in func.calls:
            targets = self.targets(func, event)
            if not targets:
                continue
            args = event[4]
            for desc in set.intersection(
                    *(target.summary.kills for target in targets)):
                local = self._translate(func, args, desc)
                if local:
                    func.callee_kills[local[1]].append(pos)
            for root, path in set.intersection(
                    *(target.summary.wipes for target in targets)):
                if root[0] == "G":
                    func.callee_wipes.append((pos, (root, path)))
                elif root[1] < len(args) and args[root[1]] != -1:
                    arg_root, arg_path = func.desc(args[root[1]])
                    func.callee_wipes.append(
                        (pos, (arg_root, arg_path + path)))

    def summarize_kills(self, func):
        """Find what a function overwrites on every returning path: single
        locations and whole objects. Returns True if the summary grew."""
        self._set_callee_kills(func)
        summary = func.summary
        before = len(summary.kills) + len(summary.wipes)
        for desc in set(func.kills) | set(func.callee_kills):
            if desc in summary.kills or desc[0][0] not in ("P", "G") or \
                    len(desc[1]) > MAX_PATH:
                continue
            reach = func.flow((0, -1), self._kill_positions(func, desc))
            if not any(reach.contains(pos) for pos, _ in func.rets):
                summary.kills.add(desc)
        wipes = func.wipes + func.callee_wipes
        for _, address in wipes:
            root, path = address
            if address in summary.wipes or root[0] not in ("P", "G") or \
                    len(path) > MAX_PATH:
                continue
            stops = [pos for pos, (other_root, other_path) in wipes
                     if other_root == root and
                     path[:len(other_path)] == other_path]
            reach = func.flow((0, -1), stops)
            if not any(reach.contains(pos) for pos, _ in func.rets):
                summary.wipes.add(address)
        return len(summary.kills) + len(summary.wipes) != before

    def _callers(self):
        callers = collections.defaultdict(set)
        for func in self.funcs.values():
            for _, event in func.calls:
                for target in self.targets(func, event):
                    callers[target.key].add(func.key)
        return callers

    def _fixpoint(self, step, callers):
        """Run `step` on every function until no summary changes."""
        work = collections.deque(self.funcs)
        queued = set(work)
        while work:
            key = work.popleft()
            queued.discard(key)
            if step(self.funcs[key]):
                for caller in sorted(callers.get(key, ())):
                    if caller not in queued:
                        queued.add(caller)
                        work.append(caller)

    def _compute_summaries(self):
        callers = self._callers()
        # Kills first: whether a free is exported depends on them.
        if self.options.kill:
            self._fixpoint(self.summarize_kills, callers)
        self._fixpoint(self.summarize, callers)

    # --- pairs --------------------------------------------------------------

    def chain(self, func, pos, origin, link):
        """List the call sites from a fact down to its leaf site."""
        line = func.blocks[pos[0]]["ev"][pos[1]][1]
        steps = [(func.name, func.file, line)]
        while link:
            kind, key, desc = link
            callee = self.funcs[key]
            entry = callee.summary.ret_freed if kind == "ret_freed" \
                else getattr(callee.summary, kind)[desc]
            line, link = entry[1][origin]
            steps.append((callee.name, callee.file, line))
        return steps

    def _is_artifact(self, fact, use):
        """With the temporal check off every position would pair with
        itself. Such a pair needs a loop, which only the check can see."""
        return not self.options.temporal and use.pos == fact.pos

    def pairs_of(self, func):
        """Yield (tier, rule, free fact, use fact, use kind) for a function."""
        frees, uses = self.collect(func)
        by_value = collections.defaultdict(list)
        by_desc = collections.defaultdict(list)
        for use in uses:
            if use.vid is not None:
                by_value[use.vid].append(use)
            for desc, _ in self._use_descs(func, use):
                if desc[1] and desc[1][-1] == LOAD:
                    by_desc[desc].append(use)
        for fact in frees:  # a later free is a use as well: a double free
            if fact.alias:
                continue
            use = UseFact(fact.pos, fact.vid, fact.desc, "free", fact.origins)
            if fact.vid is not None:
                by_value[fact.vid].append(use)
            if fact.desc[1] and fact.desc[1][-1] == LOAD:
                by_desc[fact.desc].append(use)

        for fact in frees:
            same_value = set()
            if fact.vid is not None:
                regions = self.taint(func, fact.vid, fact.pos)
                for value, reaches in regions.items():
                    for use in by_value.get(value, ()):
                        if self._is_artifact(fact, use):
                            continue
                        if self.options.redefine and \
                                func.def_pos.get(value) == use.pos:
                            continue  # defined here: a new pointer
                        if any(reach.contains(use.pos) for reach in reaches):
                            same_value.add(id(use))
                            strict = fact.must and use.kind != "extern"
                            yield (1 if strict else 2, "same-value", fact,
                                   use)
            path = fact.desc[1]
            if not path or path[-1] != LOAD or fact.desc[0][0] == "N":
                continue
            if ELEMENT in path and not self.options.elements:
                continue
            reach = self._location_reach(func, fact)
            for use in by_desc.get(fact.desc, ()):
                if id(use) in same_value:
                    continue
                if use.vid is not None and fact.vid is not None and \
                        fact.vid in func.sources(use.vid):
                    continue  # same value: decided by the taint above
                if self._is_artifact(fact, use):
                    continue
                if reach.contains(use.pos):
                    yield (2, "location", fact, use)
