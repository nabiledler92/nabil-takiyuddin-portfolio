"""Clustering that respects cannot-links.

Plain connected components chains: if a record with no work email matches two
colleagues with the same name, all three end up in one cluster, even though
the colleagues' different work emails say they are two people. Here edges are
added strongest first, and two groups are never joined if any record in one
cannot-link with any record in the other. Same result as connected components
when there are no cannot-links.
"""

from __future__ import annotations


def constrained_clusters(
    nodes: list[str],
    edges: list[tuple[str, str, float]],
    cannot_links: set[frozenset[str]],
    threshold: float,
) -> dict[str, str]:
    """Return node -> cluster id (the smallest node id in its cluster)."""
    parent = {n: n for n in nodes}
    members = {n: {n} for n in nodes}
    blocked = {n: set() for n in nodes}  # records this group may never join
    for pair in cannot_links:
        a, b = tuple(pair)
        blocked[a].add(b)
        blocked[b].add(a)

    def root(n: str) -> str:
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    # strongest evidence first; ties broken by ids so the result never varies
    for a, b, p in sorted(edges, key=lambda e: (-e[2], e[0], e[1])):
        if p < threshold:
            break
        ra, rb = root(a), root(b)
        if ra == rb or blocked[ra] & members[rb]:
            continue
        if len(members[ra]) < len(members[rb]):
            ra, rb = rb, ra
        parent[rb] = ra
        members[ra] |= members.pop(rb)
        blocked[ra] |= blocked.pop(rb)

    groups: dict[str, list[str]] = {}
    for n in nodes:
        groups.setdefault(root(n), []).append(n)
    return {n: min(group) for group in groups.values() for n in group}
