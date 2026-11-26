"""Experimental implementation of turn-based construction and feasible exchanges.

Weights (1,1); all comparisons in integer units |C|*Z. Student IDs are preserved.
"""
import random
import time
from collections import Counter
from dataclasses import dataclass

METHODS = ("D", "F2", "F3", "K2", "K3", "courses", "ties", "both")


class Problem:
    def __init__(self, inst):
        self.raw = inst
        self.ids = sorted(inst["estudiantes"])
        self.courses = tuple(inst["cursos"])
        self.m = len(self.courses)
        self.cap = inst["capacidad"]
        self.alpha = inst["alpha"]
        self.delta = inst["delta_genero"]
        self.pref = {i: set(inst["preferencias"].get(i, [])) for i in self.ids}
        self.incoming = {i: set() for i in self.ids}
        self.sep = {i: set() for i in self.ids}
        for i, peers in self.pref.items():
            for j in peers:
                self.incoming[j].add(i)
        for i, j in inst["separaciones"]:
            self.sep[i].add(j)
            self.sep[j].add(i)
        self.origin = {i: e["origen"] for i, e in inst["estudiantes"].items()}
        self.gender = {i: e["genero"] for i, e in inst["estudiantes"].items()}
        self.same_group = {g: [i for i in self.ids if self.gender[i] == g] for g in inst["grupos_genero"]}
        self.origin_total = Counter(self.origin.values())
        self.profile = {i: [(k, inst["estudiantes"][i][k]) for k in inst["criterios"]] for i in self.ids}
        self.totals = Counter(key for entries in self.profile.values() for key in entries)
        lower = Counter()
        for (k, level), total in self.totals.items():
            r = total % self.m
            lower[k] += 2*r*(self.m-r)
        self.lower = max(lower.values())


class State:
    def __init__(self, p):
        self.p = p
        self.assignment = {}
        self.members = {c: set() for c in p.courses}
        self.origins = Counter()
        self.genders = Counter()
        self.remaining = p.origin_total.copy()
        self.counts = Counter()
        self.dispersion = Counter()
        for (k, level), total in p.totals.items():
            self.dispersion[k] += p.m * total

    def update(self, i, c, sign):
        p = self.p
        if sign == 1:
            self.assignment[i] = c
            self.members[c].add(i)
        else:
            del self.assignment[i]
            self.members[c].remove(i)
        self.origins[c, p.origin[i]] += sign
        self.remaining[p.origin[i]] -= sign
        self.genders[c, p.gender[i]] += sign
        for k, level in p.profile[i]:
            key = c, k, level
            previous = p.m*self.counts[key] - p.totals[k, level]
            self.dispersion[k] += abs(previous + sign*p.m) - abs(previous)
            self.counts[key] += sign

    def eligible(self, i, c):
        p = self.p
        members = self.members[c]
        if i in self.assignment or len(members) >= p.cap[c] or p.sep[i] & members:
            return False
        g, o = p.gender[i], p.origin[i]
        # Prefix guard used in the reference; stronger than checking only the final assignment.
        if self.genders[c,g]+1-min(self.genders[d,g] for d in p.courses) > p.delta:
            return False
        demand = sum(max(0, p.alpha[o]-self.origins[d,o]-int(c == d)) for d in p.courses)
        if self.remaining[o]-1 < demand:
            return False
        reserve = sum(max(0, a-self.origins[c,b]-int(b == o)) for b, a in p.alpha.items())
        return p.cap[c]-len(members)-1 >= reserve

    def priority(self, i, c):
        p = self.p
        members = self.members[c]
        demand = sum(not (p.pref[j] & members) for j in p.incoming[i] & members)
        affinity = len(p.pref[i] & members)
        gain = 0
        for k, level in p.profile[i]:
            v = p.m*self.counts[c,k,level]-p.totals[k,level]
            gain += abs(v)-abs(v+p.m)
        return demand, affinity, gain, len(p.incoming[i])

    def unhappy(self, i):
        return not (self.p.pref[i] & self.members[self.assignment[i]])

    def partial_cost(self):
        return self.p.m*sum(self.unhappy(i) for i in self.assignment) + max(self.dispersion.values())


def select(state, queue, c, method, rng):
    window = method in ("F2", "F3")
    source = queue[:int(method[1])] if window else queue
    eligible = [i for i in source if state.eligible(i,c)]
    if not eligible:
        return None
    if window:
        return rng.choice(eligible)
    if method in ("K2", "K3"):
        ranked = sorted(eligible, key=lambda i: state.priority(i,c), reverse=True)
        return rng.choice(ranked[:int(method[1])])
    return max(eligible, key=lambda i: state.priority(i,c))


def expired(deadline):
    return deadline is not None and time.process_time() >= deadline


def transfer(state, queue, deadline):
    p = state.p
    for i in queue:
        best = None
        for c in p.courses:
            for j in sorted(state.members[c]):
                if expired(deadline):
                    raise TimeoutError
                state.update(j,c,-1)
                if state.eligible(i,c):
                    state.update(i,c,1)
                    for d in p.courses:
                        if d != c and state.eligible(j,d):
                            state.update(j,d,1)
                            candidate = state.partial_cost(), c, j, d
                            if best is None or candidate < best:
                                best = candidate
                            state.update(j,d,-1)
                    state.update(i,c,-1)
                state.update(j,c,1)
        if best is not None:
            _, c, j, d = best
            state.update(j,c,-1)
            state.update(i,c,1)
            state.update(j,d,1)
            return i
    return None


@dataclass
class Construction:
    status: str = "ok"
    blocks: int = 0
    transfers: int = 0
    window_skips: int = 0
    turns: int = 0
    assignment: dict | None = None


def construct(p, method, seed, deadline=None):
    if method not in METHODS:
        raise ValueError(method)
    rng = random.Random(seed)
    tie = list(p.ids)
    if method in ("ties", "both"):
        rng.shuffle(tie)
    rank = dict(zip(p.ids, tie))
    queue = sorted(p.ids, key=lambda i: (-len(p.incoming[i]), -len(p.sep[i]), rank[i]))
    state = State(p)
    out = Construction()
    while queue:
        out.turns += 1
        before = len(queue)
        order = list(p.courses)
        if method in ("courses","both"):
            rng.shuffle(order)
        for c in order:
            if expired(deadline):
                out.status = "budget"
                return out
            if len(state.members[c]) >= p.cap[c]:
                continue
            i = select(state,queue,c,method,rng)
            if i is not None:
                state.update(i,c,1)
                queue.remove(i)
            elif method in ("F2","F3") and any(state.eligible(j,c) for j in queue[int(method[1]):]):
                out.window_skips += 1
        if len(queue) == before:
            out.blocks += 1
            try:
                i = transfer(state,queue,deadline)
            except TimeoutError:
                out.status = "budget"
                return out
            if i is None:
                out.status = "failure"
                return out
            out.transfers += 1
            queue.remove(i)
    out.assignment = dict(state.assignment)
    return out


def improve(p, assignment, seed, work_limit, deadline=None):
    rng = random.Random(seed)
    state = State(p)
    for i in p.ids:
        state.update(i,assignment[i],1)
    f1 = sum(state.unhappy(i) for i in p.ids)
    work = accepted = lateral = 0
    stop = "work"
    while work < work_limit:
        if p.m*f1 + max(state.dispersion.values()) == p.lower:
            stop = "certificate"
            break
        if expired(deadline):
            stop = "budget"
            break
        double = p.raw["L"] <= 18 and rng.random() < 0.5
        cost = 1 + int(double)
        if work + cost > work_limit:
            break
        work += cost
        i = rng.choice(p.ids)
        a = state.assignment[i]
        if double:
            linked = sorted((p.pref[i] | p.incoming[i]) & state.members[a])
            if not linked:
                continue
            partner = rng.choice(linked)
        same = [j for j in p.same_group[p.gender[i]] if j != i]
        if not same:
            continue
        j = rng.choice(same)
        b = state.assignment[j]
        if a == b:
            continue
        moves = [(i,a,b),(j,b,a)]
        if double:
            peers = sorted(u for u in state.members[b] if u != j and p.gender[u] == p.gender[partner])
            if not peers:
                continue
            moves += [(partner,a,b),(rng.choice(peers),b,a)]
        touched = {u for u,_,_ in moves}
        touched.update(v for u,_,_ in moves for v in p.incoming[u])
        old_unhappy = sum(state.unhappy(u) for u in touched)
        old_cost = p.m*f1+max(state.dispersion.values())
        for u,source,dest in moves:
            state.update(u,source,-1)
            state.update(u,dest,1)
        invalid = any(p.sep[u] & state.members[d] for u,_,d in moves)
        invalid |= any(state.origins[c,o] < n for c in (a,b) for o,n in p.alpha.items())
        new_f1 = f1-old_unhappy+sum(state.unhappy(u) for u in touched)
        new_cost = p.m*new_f1+max(state.dispersion.values())
        if invalid or new_cost > old_cost:
            for u,source,dest in moves:
                state.update(u,dest,-1)
                state.update(u,source,1)
        else:
            accepted += int(new_cost < old_cost)
            lateral += int(new_cost == old_cost)
            f1 = new_f1
    return dict(assignment=state.assignment, work=work, improvements=accepted, lateral=lateral,
                stop=stop, tracked=p.m*f1+max(state.dispersion.values()))
