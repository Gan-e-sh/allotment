"""Exam hall allocation algorithms.

Model
-----
Each hall is a single row of seats numbered 1..capacity. Halls are filled in
the order they are listed. Rule: two students writing the same subject must not
sit in consecutive seats of the same hall. The first seat of a hall is never
adjacent to the last seat of the previous hall. An empty seat breaks adjacency,
so the algorithms may leave a seat empty when that is the only way to continue.

Three solvers are compared:
  * Greedy              - O(n*k) heuristic (n students, k subjects)
  * Brute force         - exhaustive backtracking over students, worst case O(n!)
  * Dynamic programming - memoised search over (seat, students left per subject,
                          previous subject), roughly O(T * prod(count_i + 1) * k)
Both exact solvers have a time limit so the page never hangs; hitting it is
reported as a result ("did not finish"), not as an error.
"""
import re
import sys
from collections import deque
from time import perf_counter

BRUTE_TIME_LIMIT = 2.0    # seconds
DP_TIME_LIMIT = 10.0      # seconds
EXACT_MAX_SEATS = 600     # recursion depth guard for the exact solvers

sys.setrecursionlimit(max(sys.getrecursionlimit(), 5000))


class _TimeLimit(Exception):
    pass


# ---------------------------------------------------------------- helpers
def _natural_key(text):
    """'S2' sorts before 'S10' (plain string sort would put 'S10' first)."""
    return [int(p) if p.isdigit() else p.casefold() for p in re.split(r"(\d+)", text)]


def _subject(student):
    return student["subject"].strip().casefold()


def _slots(halls):
    slots = []
    for hall_index, hall in enumerate(halls):
        for seat_no in range(1, hall["capacity"] + 1):
            slots.append({"hall": hall["name"], "hall_index": hall_index, "seat": seat_no})
    return slots


def _sorted_students(students):
    return sorted(students, key=lambda s: _natural_key(s["id"]))


def _adjacent(slots, pos):
    """True if seat `pos` directly follows seat `pos-1` in the same hall."""
    return pos > 0 and slots[pos - 1]["hall_index"] == slots[pos]["hall_index"]


def _package(arrangement, halls, students, method, elapsed, nodes, status, note):
    """Build the JSON result and independently re-verify the arrangement."""
    grouped, conflicts = [], []
    by_hall = {h["name"]: [] for h in halls}
    for entry in arrangement or []:
        by_hall[entry["hall"]].append(entry)
    for hall in halls:
        seats = sorted(by_hall[hall["name"]], key=lambda e: e["seat"])
        for a, b in zip(seats, seats[1:]):
            if b["seat"] == a["seat"] + 1 and _subject(a) == _subject(b):
                conflicts.append(f'{a["id"]} and {b["id"]} in {hall["name"]}')
        grouped.append({
            "name": hall["name"], "capacity": hall["capacity"],
            "occupied": len(seats), "empty": hall["capacity"] - len(seats),
            "seats": [{"seat": e["seat"], "id": e["id"], "name": e["name"],
                       "subject": e["subject"]} for e in seats],
        })
    assigned = len(arrangement or [])
    ids = [e["id"] for e in arrangement or []]
    complete = assigned == len(students) and len(set(ids)) == len(ids)
    ok = status == "valid" and complete and not conflicts
    if status == "valid" and not ok:
        status = "invalid"
        note = "Internal check failed: " + ("; ".join(conflicts) or "not every student was seated")
    return {
        "method": method, "status": status, "success": ok, "valid": ok,
        "elapsed_ms": round(elapsed * 1000, 3), "nodes": nodes,
        "halls": grouped if ok else [], "assigned": assigned if ok else 0,
        "total_students": len(students), "conflicts": conflicts, "note": note,
    }


# ----------------------------------------------------------------- greedy
def greedy(students, halls):
    """Seat by seat, place the subject with most students left that differs from
    the previous seat. Uses an empty seat only when no other choice exists."""
    start = perf_counter()
    slots = _slots(halls)
    queues = {}
    for s in _sorted_students(students):
        queues.setdefault(_subject(s), deque()).append(s)
    order = list(queues)
    remaining = len(students)
    arrangement, last, nodes = [], None, 0

    for pos, slot in enumerate(slots):
        if remaining == 0:
            break
        nodes += 1
        if not _adjacent(slots, pos):
            last = None
        best = None
        for key in order:
            q = queues[key]
            if q and key != last and (best is None or len(q) > len(queues[best])):
                best = key
        if best is None:
            spare = len(slots) - pos - remaining   # empty seats we can still afford
            if spare <= 0:
                return None, perf_counter() - start, nodes
            last = None                            # leave this seat empty
            continue
        arrangement.append({**slot, **queues[best].popleft()})
        remaining -= 1
        last = best
    if remaining:
        return None, perf_counter() - start, nodes
    return arrangement, perf_counter() - start, nodes


# ------------------------------------------------------------ brute force
def brute_force(students, halls, limit=BRUTE_TIME_LIMIT):
    """Try every unused student (or an empty seat) at every seat, backtracking."""
    start = perf_counter()
    deadline = start + limit
    slots = _slots(halls)
    people = _sorted_students(students)
    n, total = len(people), len(slots)
    subj = [_subject(p) for p in people]
    used = [False] * n
    seat_of = [None] * total          # index of student at each seat (None = empty)
    nodes = [0]

    def dfs(pos, left):
        nodes[0] += 1
        if nodes[0] & 255 == 0 and perf_counter() > deadline:
            raise _TimeLimit
        if left == 0:
            return True
        if total - pos < left:
            return False
        prev = seat_of[pos - 1] if _adjacent(slots, pos) else None
        for i in range(n):
            if used[i] or (prev is not None and subj[i] == subj[prev]):
                continue
            used[i] = True
            seat_of[pos] = i
            if dfs(pos + 1, left - 1):
                return True
            used[i] = False
            seat_of[pos] = None
        if total - pos - 1 >= left:       # leave seat `pos` empty
            seat_of[pos] = None
            return dfs(pos + 1, left)
        return False

    try:
        found = dfs(0, n)
    except _TimeLimit:
        return None, perf_counter() - start, nodes[0], True
    arrangement = [{**slots[p], **people[i]} for p, i in enumerate(seat_of) if i is not None] if found else None
    return arrangement, perf_counter() - start, nodes[0], False


# ---------------------------------------------------- dynamic programming
def dp_search(students, halls, limit=DP_TIME_LIMIT):
    """Memoised search. Students of one subject are interchangeable, so the state
    is (seat, students left per subject, previous subject). Failed states are
    cached so each one is explored at most once."""
    start = perf_counter()
    deadline = start + limit
    slots = _slots(halls)
    total = len(slots)
    queues = {}
    for s in _sorted_students(students):
        queues.setdefault(_subject(s), deque()).append(s)
    keys = list(queues)
    k = len(keys)
    failed = set()
    plan = []                          # subject index per seat, -1 = empty
    nodes = [0]

    def solve(pos, counts, last, left):
        nodes[0] += 1
        if nodes[0] & 255 == 0 and perf_counter() > deadline:
            raise _TimeLimit
        if left == 0:
            return True
        if total - pos < left:
            return False
        state = (pos, counts, last)
        if state in failed:
            return False
        cont = _adjacent(slots, pos + 1) if pos + 1 < total else False
        for j in sorted(range(k), key=lambda x: -counts[x]):
            if counts[j] == 0 or j == last:
                continue
            plan.append(j)
            nxt = counts[:j] + (counts[j] - 1,) + counts[j + 1:]
            if solve(pos + 1, nxt, j if cont else -1, left - 1):
                return True
            plan.pop()
        if total - pos - 1 >= left:    # empty seat
            plan.append(-1)
            if solve(pos + 1, counts, -1, left):
                return True
            plan.pop()
        failed.add(state)
        return False

    try:
        found = solve(0, tuple(len(queues[key]) for key in keys), -1, len(students))
    except _TimeLimit:
        return None, perf_counter() - start, nodes[0], True
    if not found:
        return None, perf_counter() - start, nodes[0], False
    arrangement = []
    for pos, j in enumerate(plan):
        if j >= 0:
            arrangement.append({**slots[pos], **queues[keys[j]].popleft()})
    return arrangement, perf_counter() - start, nodes[0], False


# ------------------------------------------------------------------ driver
def allocate(students, halls):
    n = len(students)
    total_seats = sum(h["capacity"] for h in halls)
    results = {}

    arr, elapsed, nodes = greedy(students, halls)
    if arr is None:
        results["greedy"] = _package(None, halls, students, "Greedy", elapsed, nodes, "no_solution",
            "Greedy got stuck: only same-subject students were left for a seat. "
            "It is a heuristic, so a valid plan might still exist.")
    else:
        results["greedy"] = _package(arr, halls, students, "Greedy", elapsed, nodes, "valid",
            "Fast heuristic: each seat gets the subject with most students left that "
            "differs from the previous seat. O(n·k).")

    exact = [
        ("brute", "Brute Force", brute_force, BRUTE_TIME_LIMIT,
         "Exhaustive backtracking over every student order. Worst case O(n!).",
         "The same exhaustive search ran out of time: its work grows factorially with the number of students."),
        ("dp", "Dynamic Programming", dp_search, DP_TIME_LIMIT,
         "Memoised search over (seat, students left per subject, previous subject); "
         "each failed state is explored once.",
         "Search ran out of time. The number of states grows with the product of the subject sizes."),
    ]
    for key, label, fn, limit, ok_note, timeout_note in exact:
        if total_seats > EXACT_MAX_SEATS:
            results[key] = _package(None, halls, students, label, 0, 0, "skipped",
                f"Skipped: the exact solvers are limited to {EXACT_MAX_SEATS} seats in total.")
            results[key]["elapsed_ms"] = None
            continue
        arr, elapsed, nodes, timed_out = fn(students, halls, limit)
        if timed_out:
            results[key] = _package(None, halls, students, label, elapsed, nodes, "timeout",
                f"Stopped after {limit:g} s without an answer. " + timeout_note)
        elif arr is None:
            results[key] = _package(None, halls, students, label, elapsed, nodes, "no_solution",
                "No valid arrangement exists for this input (every possibility was ruled out).")
        else:
            results[key] = _package(arr, halls, students, label, elapsed, nodes, "valid", ok_note)

    results["project_note"] = (
        "Divide and Conquer is intentionally not presented as a completed solver: "
        "splitting halls/students creates cross-boundary seating constraints, so a correct "
        "combine step needs additional design. It can be discussed as a limitation or "
        "implemented as a separate heuristic after the core project works."
    )
    return results
