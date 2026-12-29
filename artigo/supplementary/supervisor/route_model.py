"""Route model: n cuts in sequence, an incoming stock that may be damaged, stored stocks.

Extends supervisor_model.py, which covers one cut at a time and an undamaged blank.
Stock S0 is the incoming one and Sk the stock after cut k. The hidden state is m, the
index of the first stock with lost required material (None if there is no loss), and,
after the last cut, whether the surface is finished. Loss is absorbing: Sj has a loss
if and only if m <= j. The program is assumed to have passed the screen, so the record
of the screen is the same in every run.

events   sound, damaged              hidden condition of the incoming stock
         execute k                   controllable
         keep, over / finish, short  hidden effect of cut k (finish, short: last cut)
         compare j                   controllable, on any stored stock j <= k
         clear, loss / match, excess result, exact (clear: no loss in Sj, j < n)
         restart j                   controllable, return to stored stock Sj
         replace                     controllable, new blank, condition again hidden
         release, refer              controllable, marked
         change j                    uncontrollable, the data of cut j are revised
rules    E2 no cut on a stock that may be in L (strict) or only a preference (relaxed,
         for virtual cuts, which cost time and no material)
         E3 release only a finished stock without loss
         a restart needs a stored stock that is free of loss
         E5 compare, restart and replace are used at most K times between two changes

The supervisor enables a controllable event only if it is legal in every state that is
consistent with the observations. Only the Python standard library is used.

    python route_model.py            writes results_route.json
"""
from collections import defaultdict, deque
from functools import lru_cache
from math import ceil, log2
from pathlib import Path
import json


def start(n, uncertain):
    return frozenset({(None, 'U')} | ({(0, 'U')} if uncertain else set()))


def lost(h, j):
    return h[0] is not None and h[0] <= j


def cut(h, k, n):
    """Hidden states possible after cut k."""
    if h[0] is not None:
        return {h}
    good = {(None, 'F'), (None, 'U')} if k == n else {(None, 'U')}
    return good | {(k, 'U')}


def answer(h, j, n):
    if lost(h, j):
        return 'loss'
    return 'clear' if j < n else ('match' if h[1] == 'F' else 'excess')


def controllable(k, est, n, stored, strict, uncertain):
    """Events that are legal in every state of the estimate, with the next estimates."""
    out = {}
    if k < n and not (strict and any(lost(h, k) for h in est)):
        out['execute', k+1] = [(k+1, frozenset().union(*(cut(h, k+1, n) for h in est)))]
    for j in range(k+1):
        if j in stored:
            by = defaultdict(set)
            for h in est:
                by[answer(h, j, n)].add(h)
            out['compare', j] = [(k, frozenset(s)) for s in by.values()]
    if k == n and all(h == (None, 'F') for h in est):
        out['release', 0] = []
    for j in range(k):
        if not any(lost(h, j) for h in est):
            out['restart', j] = [(j, frozenset({(None, 'U')}))]
    out['replace', 0] = [(0, start(n, uncertain))]
    out['refer', 0] = []
    return out


def changes(k, est, n):
    """A revision of cut j keeps the stocks before it and what is known of them."""
    for j in range(1, k+1):
        yield j-1, frozenset((None, 'U') if h[0] is None or h[0] >= j else h for h in est)


def explore(n, stored, strict, uncertain):
    first = (0, start(n, uncertain))
    seen, todo = {first}, deque([first])
    release = False
    cuts = set()
    while todo:
        k, est = todo.popleft()
        moves = controllable(k, est, n, stored, strict, uncertain)
        release |= ('release', 0) in moves
        cuts |= {j for e, j in moves if e == 'execute'}
        for nxt in [t for ts in moves.values() for t in ts]+list(changes(k, est, n)):
            if nxt not in seen:
                seen.add(nxt); todo.append(nxt)
    return dict(estimates=len(seen), cuts_permitted=sorted(cuts), release_possible=release)


def attribution(n, stored, uncertain=True):
    """Worst number of further comparisons that identify m after S_n shows a loss."""
    causes = frozenset(range(0 if uncertain else 1, n+1))

    @lru_cache(None)
    def worst(c):
        if len(c) == 1:
            return 0
        best = None
        for j in stored:
            a, b = frozenset(m for m in c if m <= j), frozenset(m for m in c if m > j)
            if a and b:
                x, y = worst(a), worst(b)
                if x is not None and y is not None and (best is None or 1+max(x, y) < best):
                    best = 1+max(x, y)
        return best
    return worst(causes)


def least_release(n, stored, strict, uncertain):
    """Fewest comparisons on a run in which nothing goes wrong and the plan is released."""
    first = (0, start(n, uncertain))
    dist, todo = {first: 0}, deque([first])
    while todo:
        s = todo.popleft(); k, est = s
        moves = controllable(k, est, n, stored, strict, uncertain)
        if ('release', 0) in moves:
            return dist[s]
        for (e, j), ts in moves.items():
            if e not in ('execute', 'compare'):
                continue
            c = e == 'compare'
            for t in ts:
                if c and (None, 'U') not in t[1] and (None, 'F') not in t[1]:
                    continue                    # this answer reports a loss
                if t not in dist or dist[s]+c < dist[t]:
                    dist[t] = dist[s]+c
                    (todo.append if c else todo.appendleft)(t)
    return None


COUNTED = ('compare', 'restart', 'replace')     # E5 in the route model; propose is not modelled


def termination(n, stored, strict, uncertain, effort):
    """Runs between two inputs from outside, in controllable events.

    With effort=K, compare, restart and replace are used at most K times together.
    Returns the longest run, or a cycle if there is no limit. refer is legal in every
    state in which the supervisor decides, so a run that cannot go on ends marked."""
    def moves(s):
        k, est, used = s
        for (e, j), ts in controllable(k, est, n, stored, strict, uncertain).items():
            c = e in COUNTED
            if effort is not None and c and used >= effort:
                continue
            for t in ts or [None]:
                yield f'{e} {j}', None if t is None else (*t, used+(c and effort is not None))
    first = (0, start(n, uncertain), 0)
    depth, on, stack, trail = {}, {first}, [(first, iter(list(moves(first))))], []
    while stack:
        s, it = stack[-1]
        for e, t in it:
            if t in on:
                i = [x for x, _ in stack].index(t)
                return dict(finite=False, cycle=trail[i:]+[e])
            if t is not None and t not in depth:
                on.add(t); trail.append(e); stack.append((t, iter(list(moves(t)))))
                break
        else:
            nxt = list(moves(s))
            assert ('refer 0', None) in nxt
            depth[s] = 1+max(0 if t is None else depth[t] for _, t in nxt)
            on.discard(s); stack.pop()
            if trail:
                trail.pop()
    return dict(finite=True, longest_run=depth[first])


def cycle_without(n, stored, strict, uncertain, events):
    """A cycle that uses none of the given events, or None (breadth-first per state)."""
    first = (0, start(n, uncertain))
    seen, todo = {first}, deque([first])
    while todo:
        s = todo.popleft()
        for ts in controllable(*s, n, stored, strict, uncertain).values():
            for t in ts:
                if t not in seen:
                    seen.add(t); todo.append(t)
    for s in sorted(seen, key=str):
        back, todo = {s: ()}, deque([s])
        while todo:
            q = todo.popleft()
            for (e, j), ts in controllable(*q, n, stored, strict, uncertain).items():
                if e in events:
                    continue
                for t in ts:
                    if t == s:
                        return [*back[q], f'{e} {j}']
                    if t not in back:
                        back[t] = (*back[q], f'{e} {j}'); todo.append(t)
    return None


def main():
    rows = []
    for uncertain in (False, True):
        for strict in (True, False):
            for name, stored in (('none', ()), ('final', (2,)), ('all', (0, 1, 2))):
                r = dict(cuts=2, incoming='uncertain' if uncertain else 'sound',
                         E2='strict' if strict else 'relaxed', compared=name)
                r.update(explore(2, stored, strict, uncertain))
                r['comparisons_without_failure'] = least_release(2, stored, strict, uncertain)
                r['further_comparisons_to_identify_cut'] = attribution(2, stored, uncertain)
                rows.append(r)
    bound = {n: attribution(n, tuple(range(n+1))) for n in range(1, 65)}
    assert all(v == ceil(log2(n+1)) for n, v in bound.items())
    # after a revision of cut 2, S1 needs no new comparison
    kept = [s for s in changes(2, frozenset({(None, 'F')}), 2)][1]
    assert kept == (1, frozenset({(None, 'U')}))
    assert ('execute', 2) in controllable(*kept, 2, (0, 1, 2), True, True)
    ends = []
    for uncertain in (False, True):
        for strict in (True, False):
            for n in (1, 2, 3):
                case = (n, tuple(range(n+1)), strict, uncertain)
                assert cycle_without(*case, COUNTED) is None
                runs = {K: termination(*case, K) for K in (2, 4, 6, 8)}
                assert all(r['finite'] and r['longest_run'] <= (n+1)*(K+1) for K, r in runs.items())
                free = termination(*case, None)
                assert not free['finite']
                ends.append(dict(cuts=n, incoming='uncertain' if uncertain else 'sound',
                                 E2='strict' if strict else 'relaxed',
                                 longest_run={K: r['longest_run'] for K, r in runs.items()},
                                 cycle_if_only_compare_is_counted=cycle_without(*case, ('compare',))))
    return dict(termination=ends, two_cuts=rows, attribution_bound_checked_for_n=[1, 64])


if __name__ == '__main__':
    out = main()
    for r in out['two_cuts']+out['termination']:
        print(r)
    (Path(__file__).parent/'results_route.json').write_text(json.dumps(out, indent=1))
