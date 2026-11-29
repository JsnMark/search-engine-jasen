"""
intersect.py

holds different intersection methods
"""

import bisect

from search_engine.posting import Posting


def find_doc(dids: list[int], did: int, lo: int = 0) -> tuple[int, bool]:
    """
    Binary searches a sorted list of docids for did, starting at index lo.
    Returns (j, found):
        j     = index of the first docid >= did
        found = True if dids[j] is did
    Searching plain ints is much faster than bisect with key=lambda p: p.did,
    which calls a Python function at every step.
    """
    j = bisect.bisect_left(dids, did, lo)
    return j, j < len(dids) and dids[j] == did


def intersect1(posting_lists: list[list[Posting]]) -> list[tuple[int, list[Posting]]]:
    """
    Returns a list of (docid, posting_list) pairs 
    for a simple AND intersection of all posting lists
    """
    if not posting_lists: return []
    shortest_index = min(range(len(posting_lists)), 
                         key=lambda i: len(posting_lists[i]))
    shortest_list = posting_lists[shortest_index]
    # docids of each list as plain ints, built once, so find_doc can bisect them fast
    did_lists = [[p.did for p in pl] for pl in posting_lists]
    ptrs = [0] * len(posting_lists)   # where we last searched in each list
    result = []

    for p in shortest_list:           # each candidate doc
        row = []                      # one posting per list, same order as posting_lists
        in_all = True
        for i, pl in enumerate(posting_lists):
            if i == shortest_index:
                row.append(p)
                continue
            j, found = find_doc(did_lists[i], p.did, lo=ptrs[i])
            ptrs[i] = j               # docids only go up, so never search before j again
            if not found:
                in_all = False        # this term isn't in doc p.did
                break
            row.append(pl[j])         # did_lists[i][j] is pl[j]'s docid
        if in_all:
            result.append((p.did, row))

    return result


