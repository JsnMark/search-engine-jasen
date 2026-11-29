"""
simpleEngine.py

** does not consider order
** only simple tfidf
** unique tokens only
** ands all query terms
"""

"""
SimpleSearch PseudoCode


terms = unique(tokenize(query))
metas = [idx_lookup(t) for t in terms]
if any meta is None: return []
sort terms by meta.posting_count
candidates = intersect(posting lists, shortest first)   # docid -> postings
N = len(docTable)
for docid, postings in candidates:
    score = sum(1 + log p.tf) * log(N / meta.df)
top = heapq.nlargest(k, ...)
return [docTable.url(d) for d, _ in top]
"""

import heapq
import logging
import math
from pathlib import Path
import time
import pprint

from search_engine.searchEngines.base import SearchEngine
from search_engine.tokenizer import tokenize
from search_engine.storage.inverted import InvIndexReader, IdxEntry
from search_engine.intersect import intersect1
from search_engine.posting import Posting

class SimpleEngine(SearchEngine):
    def __init__(self, name: str):
        self.logger = logging.getLogger(f"{self.__class__.__name__}")
        super().__init__(name)
        self.invIndexReader.load_lex()
        self.logger.info(f'Using stemmer "{self.stemmer.name}"')
        
        


    # How much one occurrence in <title> / in h1-h3, b, strong, em counts,
    # on top of the body occurrence it already has (body text includes them)
    TITLE_WEIGHT = 10
    IMPORTANT_WEIGHT = 2

    def term_weight(self, p: Posting) -> float:
        """
        Log-scaled tf where title and important occurrences count extra:
            1 + log10(tf + TITLE_WEIGHT * title_count + IMPORTANT_WEIGHT * important_count)
        """
        weighted_tf = (p.tf
                       + self.TITLE_WEIGHT * p.title_count
                       + self.IMPORTANT_WEIGHT * p.important_count)
        return 1 + math.log10(weighted_tf)

    def search(self, query: str, top_k=5) -> list[str]:
        terms = list(set(tokenize(query, self.stemmer)))
        self.logger.debug(f"Tokens: {terms}")
        idx_metas: list[IdxEntry] = []
        for term in terms: # do this because pylance is the most stupid thing to exist and it cant detect an any check from static analysis
            meta = self.invIndexReader.idx_lookup(term)
            if meta is None:
                return []   
            idx_metas.append(meta)
        posting_lists = [self.invIndexReader.read_postings(meta) for meta in idx_metas]
        candidates = intersect1(posting_lists)

        # idf for each term, in the same order as idx_metas / each candidate row
        n = len(self.docTableReader)
        idfs = [math.log10(n / meta.postings_count) for meta in idx_metas]

        scores = []   # (score, docid)
        for docid, postings in candidates:
            # postings[i] is term i posting in this doc, so it zips with idfs[i]
            score = sum(self.term_weight(p) * idf for p, idf in zip(postings, idfs))
            scores.append((score, docid))

        top = heapq.nlargest(top_k, scores)
        self.logger.debug(f"{len(candidates)} candidates, top: {top}")
        return [self.docTableReader.url(docid) for _, docid in top]
