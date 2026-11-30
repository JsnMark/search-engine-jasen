"""
engine1.py

simple engine that uses OR, tfidf, and order

** ORs all query terms (a doc only needs one of them)
** scores term at a time, adding to a running score per doc
** tfidf + bonus for query words appearing close together, in query order
** query order and repeated words are kept
"""

"""
Engine1 PseudoCode


terms = tokenize(query) without stopwords     # keeps order and repeats
scores = {}           # docid -> score
last_positions = {}   # docid -> positions of the last query term found in that doc
for t in terms:
    meta = idx_lookup(t), skip t if not found
    idf = log(N / (1 + df))
    for p in postings(t):
        bonus = proximity(last_positions[p.did], p.positions)  # 0 if first term in doc
        scores[p.did] += (1 + log p.tf) * idf + bonus
        last_positions[p.did] = p.positions
top = heapq.nlargest(k, scores)
return [docTable.url(d) for d in top]
"""

import heapq
import logging
import math

from search_engine.searchEngines.base import SearchEngine
from search_engine.tokenizer import tokenize

# The index keeps stopwords, so drop them from the query instead.
# Compared before stemming. No apostrophes, since tokenize() removes them.
STOPWORDS = frozenset("""
    a about above after again against all am an and any are as at be because
    been before being below between both but by can could did do does doing
    down during each few for from further had has have having he her here hers
    herself him himself his how i if in into is it its itself just me more most
    my myself no nor not now of off on once only or other our ours ourselves
    out over own same she should so some such than that the their theirs them
    themselves then there these they this those through to too under until up
    very was we were what when where which while who whom why will with would
    you your yours yourself yourselves
    arent cant couldnt didnt doesnt dont hadnt hasnt havent isnt shouldnt
    thats wasnt werent wont wouldnt youre
""".split())


class Engine1(SearchEngine):
    # (largest gap, bonus), smallest gap first. Larger gaps get no bonus.
    PROXIMITY_BONUSES = ((1, 1.0), (4, 0.5), (10, 0.25))
    MAX_GAP = PROXIMITY_BONUSES[-1][0]

    def __init__(self, name: str):
        self.logger = logging.getLogger(f"{self.__class__.__name__}")
        super().__init__(name)
        self.invIndexReader.load_lex()
        self.logger.info(f'Using stemmer "{self.stemmer.name}"')

    def query_terms(self, query: str) -> list[str]:
        """
        Tokenizes the query, removes stopwords, then stems like the index
        """
        tokens = [t for t in tokenize(query) if t not in STOPWORDS]
        return self.stemmer.stem_all(tokens)

    def gap_bonus(self, gap: int) -> float:
        for max_gap, bonus in self.PROXIMITY_BONUSES:
            if gap <= max_gap:
                return bonus
        return 0.0

    def proximity_score(self, prev_positions: list[int], curr_positions: list[int]) -> float:
        """
        Two pointer walk over two sorted position lists. Adds a bonus for each
        pair where curr comes shortly after prev. Each position is used at most once.
        """
        score = 0.0
        i = j = 0   # prev_positions[i], curr_positions[j]
        while i < len(prev_positions) and j < len(curr_positions):
            gap = curr_positions[j] - prev_positions[i]
            if gap <= 0:                # curr is not after prev, try a later curr
                j += 1
            elif gap > self.MAX_GAP:    # too far apart, try a later prev
                i += 1
            else:
                score += self.gap_bonus(gap)
                i += 1
                j += 1
        return score

    def search(self, query: str, top_k=5) -> list[str]:
        terms = self.query_terms(query)
        self.logger.debug(f"Tokens: {terms}")

        n = len(self.docTableReader)
        scores: dict[int, float] = {}                 # docid -> score
        last_positions: dict[int, list[int]] = {}     # docid -> positions of the last term found

        for term in terms:
            meta = self.invIndexReader.idx_lookup(term)
            if meta is None:
                continue   # OR, so the other terms can still match
            idf = math.log(n / (1 + meta.postings_count))

            for p in self.invIndexReader.read_postings(meta):
                bonus = 0.0
                if p.did in last_positions:
                    bonus = self.proximity_score(last_positions[p.did], p.positions)
                tfidf = (1 + math.log(p.tf)) * idf
                scores[p.did] = scores.get(p.did, 0.0) + tfidf + bonus
                last_positions[p.did] = p.positions

        top = heapq.nlargest(top_k, scores.items(), key=lambda item: item[1])
        self.logger.debug(f"{len(scores)} candidates, top: {top}")
        return [self.docTableReader.url(docid) for docid, _ in top]
