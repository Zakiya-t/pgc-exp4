
#!/usr/bin/env python3

"""
Two-core cache coherence simulator:
MSI vs MESI vs MOESI.

Workload:
Core 0 reads and writes counter x.
Core 1 reads and writes counter y.

Adjacent layout: x and y share cache line A.
Padded layout: x and y occupy separate lines A and B.
"""

import sys


def make_cores(n=2):
    return [dict() for _ in range(n)]


def access(proto, caches, core, line, op, st):
    me = caches[core]
    state = me.get(line, 'I')

    others = [i for i in range(len(caches)) if i != core]
    holders = [
        i for i in others
        if caches[i].get(line, 'I') != 'I'
    ]

    if op == 'R':

        if state != 'I':
            return

        st['BusRd'] += 1
        new_state = 'S'

        for i in holders:
            other_state = caches[i][line]

            if other_state == 'M':
                if proto == 'MOESI':
                    caches[i][line] = 'O'
                    st['c2c'] += 1
                else:
                    caches[i][line] = 'S'
                    st['writeback'] += 1

            elif other_state == 'O':
                st['c2c'] += 1

            elif other_state == 'E':
                caches[i][line] = 'S'

        if not holders and proto in ('MESI', 'MOESI'):
            new_state = 'E'

        me[line] = new_state

    else:

        if state == 'M':
            return

        if state == 'E':
            me[line] = 'M'
            st['silent E->M'] += 1
            return

        if state in ('S', 'O'):
            st['BusUpgr'] += 1

        else:
            st['BusRdX'] += 1

            for i in holders:
                other_state = caches[i][line]

                if other_state in ('M', 'O'):
                    if proto == 'MOESI':
                        st['c2c'] += 1
                    else:
                        st['writeback'] += 1

        for i in holders:
            caches[i][line] = 'I'
            st['invalidations'] += 1

        me[line] = 'M'


def run(proto, layout, iterations):

    stats = dict.fromkeys([
        'BusRd',
        'BusRdX',
        'BusUpgr',
        'silent E->M',
        'invalidations',
        'writeback',
        'c2c'
    ], 0)

    caches = make_cores()

    if layout == 'adjacent':
        lx, ly = 'A', 'A'
    else:
        lx, ly = 'A', 'B'

    trace = []

    for _ in range(iterations):
        trace.extend([
            (0, lx, 'R'),
            (0, lx, 'W'),
            (1, ly, 'R'),
            (1, ly, 'W')
        ])

    log = []

    for core, line, op in trace:

        access(proto, caches, core, line, op, stats)

        log.append((
            core,
            line,
            op,
            caches[0].get('A', 'I'),
            caches[1].get('A', 'I')
        ))

    stats['bus transactions'] = (
        stats['BusRd']
        + stats['BusRdX']
        + stats['BusUpgr']
    )

    return stats, log


if __name__ == '__main__':

    iterations = int(sys.argv[1]) if len(sys.argv) > 1 else 1000

    print("State trace: first 2 iterations, adjacent layout")
    print("Cache line A: Core 0 state / Core 1 state")

    for proto in ('MSI', 'MESI', 'MOESI'):

        _, log = run(proto, 'adjacent', 2)

        print(f"\n{proto}:")

        for core, line, op, s0, s1 in log:
            print(
                f"  Core {core} {op} "
                f"-> C0={s0} C1={s1}"
            )

    print(f"\nTotals for {iterations} iterations")

    keys = [
        'bus transactions',
        'BusRd',
        'BusRdX',
        'BusUpgr',
        'invalidations',
        'writeback',
        'c2c',
        'silent E->M'
    ]

    print(
        f"{'Layout':9} {'Protocol':6} "
        + " ".join(f"{key:>16}" for key in keys)
    )

    for layout in ('adjacent', 'padded'):

        for proto in ('MSI', 'MESI', 'MOESI'):

            stats, _ = run(proto, layout, iterations)

            print(
                f"{layout:9} {proto:6} "
                + " ".join(
                    f"{stats[key]:16d}" for key in keys
                )
            )
