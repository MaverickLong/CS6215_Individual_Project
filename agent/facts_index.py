"""Symbolic lookups over the frontend facts, and the witness check.

The agent may ask where a function is defined and who calls it. The answers
come from the LLVM facts, not from text search, so macros and formatting do
not confuse them. The same index checks the witness of a verdict: every step
must lie in the function it names, every call step must be a call that
exists in the facts, and two steps in one call of a function must be in an
order its control flow graph allows.
"""

import collections
import json
import os

SLACK = 3  # lines a step may lie outside the span the debug info gives
MAX_ROWS = 60


class Function:
    def __init__(self, name, file, line):
        self.name = name
        self.file = file
        self.line = line
        self.end = line
        self.calls = collections.defaultdict(set)  # line -> callee names
        self.at = collections.defaultdict(list)    # line -> positions
        self.successors = []                       # block -> next blocks
        self._reach = {}

    def blocks_after(self, block):
        """The blocks control can reach after leaving `block`."""
        if block not in self._reach:
            seen, work = set(), list(self.successors[block])
            while work:
                current = work.pop()
                if current not in seen:
                    seen.add(current)
                    work += self.successors[current]
            self._reach[block] = seen
        return self._reach[block]

    def can_follow(self, first, second):
        """Tell whether line `second` can execute after line `first` in one
        call of this function. None when a line has no instruction."""
        if first == second:
            return True
        if not self.at[first] or not self.at[second]:
            return None
        for block, index in self.at[first]:
            later = self.blocks_after(block)
            for other, other_index in self.at[second]:
                if other in later or (other == block and other_index > index):
                    return True
        return False


class FactsIndex:
    """Functions and call sites of one program, keyed by name."""

    def __init__(self, fact_files, rename=lambda path: path):
        self.functions = collections.defaultdict(list)
        self.callers = collections.defaultdict(list)
        self.declared = set()
        for path in fact_files:
            with open(path) as handle:
                data = json.load(handle)
            for raw in data["functions"]:
                self._add(raw, rename)

    def _add(self, raw, rename):
        if not raw["defined"]:
            self.declared.add(raw["name"])
            return
        path = raw.get("file", "?")
        if not os.path.isabs(path):
            path = os.path.join(raw.get("dir", ""), path)
        func = Function(raw["name"], rename(os.path.normpath(path)),
                        raw.get("line", 0))
        if any(func.file == other.file and func.line == other.line
               for other in self.functions[func.name]):
            return  # the same definition seen through another module
        for number, block in enumerate(raw["blocks"]):
            func.successors.append(block["s"])
            for position, event in enumerate(block["ev"]):
                line = event[1]
                func.end = max(func.end, line)
                if line:
                    func.at[line].append((number, position))
                if event[0] != "c":
                    continue
                # An indirect call has no name; None stands for any callee.
                func.calls[line].add(event[3])
                if event[3]:
                    self.callers[event[3]].append((func, line))
        self.functions[func.name].append(func)

    def definition(self, name):
        """Describe where the function `name` is defined."""
        found = self.functions.get(name)
        if not found:
            if name in self.declared:
                return ("%s is declared but has no body in the analysed "
                        "code. It is a library function." % name)
            return ("No function named %s in the facts. It may be a macro, "
                    "a type or a variable. Use search." % name)
        return "\n".join("%s: %s lines %d to %d" % (
            func.name, func.file, func.line, func.end) for func in found)

    def callers_of(self, name):
        """List the call sites of the function `name`."""
        sites = sorted({(func.file, line, func.name)
                        for func, line in self.callers.get(name, ())})
        if not sites:
            return ("No direct call to %s in the facts. It may be called "
                    "through a function pointer, or not at all." % name)
        rows = ["%s:%d in %s" % site for site in sites[:MAX_ROWS]]
        if len(sites) > MAX_ROWS:
            rows.append("... and %d more" % (len(sites) - MAX_ROWS))
        return "\n".join(rows)

    def check_location(self, name, file, line):
        """Return why (file, line) is not inside function `name`, or None."""
        found = self._find(name, file)
        if not found:
            return "no function %s in the facts" % name
        if any(same_file(func.file, file)
               and func.line - SLACK <= line <= func.end + SLACK
               for func in found):
            return None
        return "%s:%s is not inside %s (%s)" % (
            file, line, name, ", ".join("%s lines %d to %d" % (
                func.file, func.line, func.end) for func in found))

    def _find(self, name, file):
        """Return the definitions of `name`, preferring the one in `file`."""
        found = self.functions.get(name, [])
        same = [func for func in found if same_file(func.file, file)]
        return same or found

    def check_witness(self, steps, free_points, use_points):
        """Return the list of problems of a witness, empty if it holds.

        `free_points` and `use_points` are the (file, line) points on the
        free chain and on the use chains of the pairs the witness is for.
        """
        problems = []
        free_at = use_at = None
        earlier = {}  # function name -> (step number, line, definitions)
        entered = {}  # function name -> last step that calls into it
        for number, step in enumerate(steps, start=1):
            where = "step %d" % number
            name, file = step.get("function", ""), step.get("file", "")
            line, kind = step.get("line", 0), step.get("kind", "")
            found = self._find(name, file)
            if not found:
                problems.append("%s: no function %s in the facts" % (
                    where, name))
                continue
            inside = [func for func in found
                      if same_file(func.file, file)
                      and func.line - SLACK <= line <= func.end + SLACK]
            if not inside:
                spans = ", ".join("%s lines %d to %d" % (
                    func.file, func.line, func.end) for func in found)
                problems.append("%s: %s:%s is not inside %s (%s)" % (
                    where, file, line, name, spans))
                continue
            # Two steps in one call of a function must be in an order the
            # control flow graph allows. A call step into the function in
            # between starts a new call, where any line can be reached.
            if name in earlier:
                before, before_line, definitions = earlier[name]
                if entered.get(name, 0) < before and not any(
                        func.can_follow(before_line, line) is not False
                        for func in definitions if func in inside):
                    problems.append(
                        "%s: line %d of %s cannot execute after line %d "
                        "(step %d) in the same call of %s. Its control flow "
                        "graph has no such path. If %s is called again in "
                        "between, add that call as a step of kind call"
                        % (where, line, name, before_line, before, name,
                           name))
            earlier[name] = (number, line, inside)
            if kind == "call" and step.get("callee"):
                entered[step["callee"]] = number
            point = (os.path.basename(file), line)
            if kind == "call":
                callee = step.get("callee", "")
                callees = set()
                for func in inside:
                    callees |= func.calls.get(line, set())
                if not callees:
                    problems.append("%s: no call at %s:%s" % (
                        where, file, line))
                elif callee not in callees and None not in callees:
                    problems.append("%s: the call at %s:%s goes to %s, "
                                    "not to %s" % (
                                        where, file, line,
                                        ", ".join(sorted(callees)), callee))
            elif kind == "free" and free_at is None:
                if point in free_points:
                    free_at = number
                else:
                    problems.append("%s: %s:%s is not the free site of "
                                    "this pair or a call on its free chain"
                                    % (where, file, line))
            elif kind == "use":
                if point in use_points:
                    use_at = number
                else:
                    problems.append("%s: %s:%s is not one of the use sites "
                                    "this verdict covers or a call on "
                                    "their use chains" % (where, file, line))
        if free_at is None:
            problems.append("the witness has no valid step of kind free")
        if use_at is None:
            problems.append("the witness has no valid step of kind use")
        if free_at and use_at and use_at < free_at:
            problems.append("the use step comes before the free step. List "
                            "the steps in execution order")
        return problems


def same_file(left, right):
    """Compare two paths loosely: one may be a suffix of the other."""
    left, right = os.path.normpath(left), os.path.normpath(right)
    return left == right or left.endswith("/" + right) \
        or right.endswith("/" + left)


def chain_points(steps):
    return {(os.path.basename(file), line) for _, file, line in steps}
