"""Discrete-event model of plan revision for one requirement.

Builds the plant G and the specification, synthesises the supremal controllable
nonblocking supervisor by the standard fixed-point iteration, and tests
observability of the resulting closed-loop behaviour under three event sets:
  screen      the geometric comparison results are not observed
  exact       comparison results are observed and correct
  tolerant    comparison may answer 'match' for a stock that is not finished
  guarded     a third answer, 'unclear', is returned inside the uncertainty band
Three ablations remove one capability at a time from the 'exact' case.
E4 can count the failed checks that the supervisor observes (count='observed',
used in the article) or every failed check that occurs (count='occurred'). The two
differ only when check results are hidden. termination() adds requirement E5, a
budget K on proposals and comparisons, and tests that every run is finite.
hidden_branches() gives the pair of runs behind Proposition 1, and
incoming_estimate() shows what an uncertain incoming stock would change.
Only the Python standard library is used.
"""
from collections import deque, defaultdict
from itertools import product
import json, sys

# event: (controllable, observable)
EVENTS = {
    'propose': (1, 1), 'execute': (1, 1), 'compare': (1, 1), 'edit': (1, 1),
    'restart': (1, 1), 'refer': (1, 1), 'release': (1, 1),
    'pass': (0, 1), 'conflict': (0, 1), 'missing': (0, 1),
    'finish': (0, 0), 'short': (0, 0), 'over': (0, 0),
    'match': (0, 1), 'excess': (0, 1), 'loss': (0, 1),
    'unclear': (0, 1), 'change': (0, 1), 'supply': (0, 1),
}
COMPARISON = ('match', 'excess', 'loss', 'unclear')


def plant(tolerant=False, guarded=False, without=()):
    """State = (phase, true stock, evidence).

    phase    idle, screening, screened, cutting, cut, comparing, referred, released
    stock    U unfinished, F finished, L required material lost
    evidence none, conflict, missing, pass, match, excess, loss, unclear
    """
    def step(q):
        ph, st, ev = q
        out = {}
        if ph == 'idle':
            out['propose'] = ('screening', st, 'none')
            out['refer'] = ('referred', st, ev)
        if ph == 'screening':
            out['pass'] = ('screened', st, 'pass')
            out['conflict'] = ('screened', st, 'conflict')
            out['missing'] = ('screened', st, 'missing')
        if ph == 'screened':
            out['execute'] = ('cutting', st, ev)
            out['edit'] = ('idle', st, 'none')
            out['refer'] = ('referred', st, ev)
        if ph == 'cutting':              # unobservable outcome of virtual cutting
            if st == 'L':
                out['over'] = ('cut', 'L', ev)
            else:
                out['finish'] = ('cut', 'F', ev)
                out['over'] = ('cut', 'L', ev)
                if st == 'U':
                    out['short'] = ('cut', 'U', ev)
        if ph == 'cut':
            out['compare'] = ('comparing', st, ev)
            out['release'] = ('released', st, ev)
            out['edit'] = ('idle', st, 'none')
            out['restart'] = ('idle', 'U', 'none')
            out['refer'] = ('referred', st, ev)
        if ph == 'comparing':
            truth = {'F': 'match', 'U': 'excess', 'L': 'loss'}[st]
            out[truth] = ('cut', st, truth)
            if tolerant and st == 'U':
                out['match'] = ('cut', st, 'match')
            if guarded:
                out['unclear'] = ('cut', st, 'unclear')
        if ph == 'referred':
            out['supply'] = ('idle', 'U', 'none')
        if ph in ('screened', 'cut', 'released'):
            # drawing, tool, set-up or inventory revision: restart from the blank
            out['change'] = ('idle', 'U', 'none')
        return {e: r for e, r in out.items() if e not in without}
    start = ('idle', 'U', 'none')
    trans, seen, todo = {}, {start}, deque([start])
    while todo:
        q = todo.popleft()
        trans[q] = step(q)
        for r in trans[q].values():
            if r not in seen:
                seen.add(r); todo.append(r)
    return start, trans, {q for q in seen if q[0] in ('released', 'referred')}


def specification(budget):
    """Monitor state: failed comparisons since the last information from outside.
    Returns the event filter applied to (plant state, monitor)."""
    def legal(q, n, e):
        ph, st, ev = q
        if e == 'execute' and ev != 'pass':
            return False                       # E1 supported proposal
        if e == 'execute' and st == 'L':
            return False                       # E2 no cut on a damaged branch
        if e == 'release' and st != 'F':
            return False                       # E3 released stock meets the target
        if e in ('propose',) and n >= budget:
            return False                       # E4 bounded repetition
        return True

    def monitor(n, e):
        if e in ('excess', 'loss', 'conflict', 'missing', 'unclear'):
            return min(n + 1, budget)
        if e in ('change', 'supply', 'release'):
            return 0
        return n
    return legal, monitor


def compose(plant_, budget):
    start, trans, marked = plant_
    legal, monitor = specification(budget)
    s0 = (start, 0)
    K, bad, seen, todo = {}, set(), {s0}, deque([s0])
    while todo:
        s = todo.popleft(); q, n = s
        K[s] = {}
        for e, r in trans[q].items():
            if not legal(q, n, e):
                if not EVENTS[e][0]:
                    bad.add(s)
                continue
            t = (r, monitor(n, e))
            K[s][e] = t
            if t not in seen:
                seen.add(t); todo.append(t)
    return s0, K, {s for s in K if s[0] in marked}, bad


def synthesise(s0, K, marked, bad):
    good = set(K) - bad
    rounds = 0
    while True:
        rounds += 1
        # coreachable within good
        rev = defaultdict(set)
        for s in good:
            for e, t in K[s].items():
                if t in good:
                    rev[t].add(s)
        co, todo = set(marked & good), deque(marked & good)
        while todo:
            t = todo.popleft()
            for s in rev[t]:
                if s not in co:
                    co.add(s); todo.append(s)
        new = {s for s in co if all(t in co for e, t in K[s].items() if not EVENTS[e][0])}
        if new == good:
            break
        good = new
    if s0 not in good:
        return None, rounds
    sup = {s: {e: t for e, t in K[s].items() if t in good} for s in good}
    reach, todo = {s0}, deque([s0])
    while todo:
        for t in sup[todo.popleft()].values():
            if t not in reach:
                reach.add(t); todo.append(t)
    return {s: sup[s] for s in reach}, rounds


def observability(s0, sup, trans, hidden=()):
    """Return a shortest conflicting pair (projection, event, two strings), or None.

    The closed-loop language is observable iff no two strings with the same
    projection require different decisions on a controllable event that the plant
    can execute after both (Lin and Wonham, 1988)."""
    obs = {e for e, (c, o) in EVENTS.items() if o and e not in hidden}
    first = (s0, s0)
    paths = {first: ((), ())}
    todo = deque([first])
    while todo:
        p = todo.popleft(); a, b = p
        for e, (c, _) in EVENTS.items():
            if c and e in sup[a] and e not in sup[b] and e in trans[b[0]]:
                return dict(event=e, enabled_after=list(paths[p][0]),
                            disabled_after=list(paths[p][1]))
        moves = []
        for e in obs:
            if e in sup[a] and e in sup[b]:
                moves.append(((sup[a][e], sup[b][e]), e, e))
        for e in EVENTS:
            if e not in obs:
                if e in sup[a]: moves.append(((sup[a][e], b), e, None))
                if e in sup[b]: moves.append(((a, sup[b][e]), None, e))
        for t, x, y in moves:
            if t not in paths:
                u, v = paths[p]
                paths[t] = (u + ((x,) if x else ()), v + ((y,) if y else ()))
                todo.append(t)
    return None


def partial_observation(plant_, budget, hidden=(), count='observed'):
    """Permit-if-safe-in-every-consistent-state supervisor on the plant itself."""
    start, trans, marked = plant_
    legal, monitor = specification(budget)
    obs = {e for e, (c, o) in EVENTS.items() if o and e not in hidden}

    def silent(n, e):                          # counter after an unobserved event
        return monitor(n, e) if count == 'occurred' else n

    def ureach(X):
        X = set(X); todo = list(X)
        while todo:
            q, n = todo.pop()
            for e, r in trans[q].items():
                if e not in obs:
                    t = (r, silent(n, e))
                    if t not in X:
                        X.add(t); todo.append(t)
        return frozenset(X)

    def enabled(X, e):
        return all(e not in trans[q] or legal(q, n, e) for q, n in X)
    x0 = ureach([(start, 0)])
    seen, todo, arcs = {x0}, deque([x0]), {}
    pairs = defaultdict(set)
    while todo:
        X = todo.popleft(); arcs[X] = {}
        for e in obs:
            nxt = {(trans[q][e], monitor(n, e)) for q, n in X if e in trans[q]}
            if not nxt or (EVENTS[e][0] and not enabled(X, e)):
                continue
            Y = ureach(nxt); arcs[X][e] = Y
            if Y not in seen:
                seen.add(Y); todo.append(Y)
    # closed loop on (plant state, monitor, estimate) for blocking and safety
    c0 = ((start, 0), x0); reach, todo = {c0}, deque([c0]); g = {}
    released = set()
    while todo:
        c = todo.popleft(); (q, n), X = c; g[c] = set()
        for e, r in trans[q].items():
            if e in obs:
                if e not in arcs[X]: continue
                d = ((r, monitor(n, e)), arcs[X][e])
            else:
                d = ((r, silent(n, e)), X)
            if e == 'release': released.add(q[1])
            g[c].add(d)
            if d not in reach: reach.add(d); todo.append(d)
    rev = defaultdict(set)
    for c, ds in g.items():
        for d in ds: rev[d].add(c)
    co = {c for c in reach if c[0][0] in marked}; todo = deque(co)
    while todo:
        for s in rev[todo.popleft()]:
            if s not in co: co.add(s); todo.append(s)
    return dict(estimates=len(seen), closed_loop_states=len(reach),
                nonblocking=len(co) == len(reach),
                stock_states_released=sorted(released))


def termination(plant_, budget, effort, hidden=()):
    """Runs of the safe policy between two inputs from outside (change, supply).

    With effort=K, propose and compare are disabled after K uses (E5). Returns
    whether all runs are finite, the longest one, and whether each ends marked.
    With effort=None the requirement is absent and a repeatable cycle is sought."""
    start, trans, marked = plant_
    legal, monitor = specification(budget)
    obs = {e for e, (c, o) in EVENTS.items() if o and e not in hidden}
    spend = ('propose', 'compare')

    def ureach(X):
        X = set(X); todo = list(X)
        while todo:
            q, n = todo.pop()
            for e, r in trans[q].items():
                if e not in obs and (r, n) not in X:
                    X.add((r, n)); todo.append((r, n))
        return frozenset(X)

    def moves(s):
        (q, n), X, k = s
        for e, r in trans[q].items():
            if e in ('change', 'supply'):
                continue
            if e not in obs:
                yield e, ((r, n), X, k); continue
            poss = [(p, i) for p, i in X if e in trans[p]]
            if EVENTS[e][0] and not all(legal(p, i, e) for p, i in poss):
                continue
            if effort is not None and e in spend and k >= effort:
                continue
            Y = ureach({(trans[p][e], monitor(i, e)) for p, i in poss})
            yield e, ((r, monitor(n, e)), Y, k + (effort is not None and e in spend))

    # iterative depth-first search: longest path, or a cycle if there is one
    s0 = ((start, 0), ureach([(start, 0)]), 0)
    depth, on, stack, ends = {}, {s0}, [(s0, iter(list(moves(s0))))], True
    trail = []
    while stack:
        s, it = stack[-1]
        for e, t in it:
            if t in on:
                i = [x for x, _ in stack].index(t)
                return dict(finite=False, cycle=trail[i:] + [e])
            if t not in depth:
                on.add(t); trail.append(e); stack.append((t, iter(list(moves(t)))))
                break
        else:
            nxt = [t for _, t in moves(s)]
            if not nxt and s[0][0] not in marked:
                ends = False
            depth[s] = 1 + max(depth[t] for t in nxt) if nxt else 0
            on.discard(s); stack.pop()
            if trail: trail.pop()
    return dict(finite=True, longest_run=depth[s0], every_run_ends_marked=ends)


def hidden_branches(budget=3):
    """Two runs of the plant from its own initial state U that differ only in the
    unobservable effect of the cut. Up to the cut both give the same observations,
    so a supervisor without comparison results decides alike in F and in L."""
    start, trans, _ = plant()
    legal, monitor = specification(budget)
    runs = {}
    for effect, result in (('finish', 'match'), ('over', 'loss')):
        q, n, seen = start, 0, []
        for e in ('propose', 'pass', 'execute', effect):
            assert e in trans[q] and legal(q, n, e)
            q, n = trans[q][e], monitor(n, e)
            if EVENTS[e][1]:
                seen.append(e)
        before = dict(observed=list(seen), stock=q[1], release_allowed_by_E3=legal(q, n, 'release'))
        q, n = trans[q]['compare'], monitor(n, 'compare')
        assert result in trans[q]
        q, n = trans[q][result], monitor(n, result)
        runs[effect] = dict(initial_state=start, after_cut=before, comparison=result,
                            release_after_comparison=legal(q, n, 'release'))
    a, b = runs['finish']['after_cut'], runs['over']['after_cut']
    assert a['observed'] == b['observed'] and a['stock'] != b['stock']
    assert a['release_allowed_by_E3'] and not b['release_allowed_by_E3']
    return runs


def incoming_estimate(stocks, budget=3):
    """Is execute permitted after propose, pass if the incoming stock is only known
    to be one of the given states? {'U'} is the initial state of the plant. A
    damaged incoming stock 'L' is an extension that the plant does not contain."""
    legal, _ = specification(budget)
    return all(legal(('screened', st, 'pass'), 0, 'execute') for st in stocks)


def main(budget=3):
    out = {'budget': budget, 'events': {e: dict(controllable=bool(c), observable=bool(o))
                                        for e, (c, o) in EVENTS.items()}}
    cases = (('screen', {}, COMPARISON), ('exact', {}, ()),
             ('tolerant', dict(tolerant=True), ()), ('guarded', dict(guarded=True), ()),
             ('no_referral', dict(without=('refer',)), ()),
             ('no_restart', dict(without=('restart',)), ()),
             ('no_screen_result', dict(without=()), ('pass', 'conflict', 'missing')))
    for name, opts, hidden in cases:
        P = plant(**opts)
        s0, K, m, bad = compose(P, budget)
        sup, rounds = synthesise(s0, K, m, bad)
        assert sup is not None
        out[name] = dict(
            plant_states=len(P[1]), plant_transitions=sum(map(len, P[1].values())),
            legal_states=len(K), legal_nonblocking=len(sup) == len(K), uncontrollable_violations=len(bad),
            supervisor_states=len(sup), iterations=rounds,
            supervisor_transitions=sum(map(len, sup.values())),
            observability_conflict=observability(s0, sup, P[1], hidden),
            safe_partial_observation=partial_observation(P, budget, hidden))
        if hidden:
            out[name]['counting_hidden_failures'] = partial_observation(P, budget, hidden, 'occurred')
    # no comparison at all, and two cases for termination
    out['no_comparison'] = dict(safe_partial_observation=partial_observation(plant(without=('compare',)), budget))
    out['termination'] = {
        name: {str(k): termination(plant(**opts), budget, k) for k in (None, 2, 4, 6, 8)}
        for name, opts in (('exact', {}), ('guarded', dict(guarded=True)))}
    out['hidden_branches'] = hidden_branches(budget)
    out['execute_permitted_for_incoming_stock'] = {
        '+'.join(x): incoming_estimate(x, budget) for x in ('U', 'L', 'UL')}
    return out


if __name__ == '__main__':
    b = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    print(json.dumps(main(b), indent=1))
