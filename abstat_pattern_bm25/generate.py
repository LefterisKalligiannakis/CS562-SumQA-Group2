"""Rank ABSTAT patterns using only the summary JSON and question text."""

# =====================================================================================================
# COMMENTS ADDED FOR UNDERSTANDING. THE CODE ITSELF IS UNCHANGED.
#
# BIG PICTURE
#   Goal  : give the LLM a DIFFERENT part of the ABSTAT summary for every question, instead of the same
#           fixed list for all questions. The patterns that best match the words of the question come
#           first, and the list is cut to the token budget.
#   Input : --bench    the benchmark (*.gold.jsonl). Only the question id and the question TEXT are used
#                      (never the gold SPARQL, so no answer leaks into the context).
#           --summary  the ABSTAT summary JSON written by summaries/create_summaries.py.
#           --budget   how many context tokens each question may use.
#   Output: --out      a JSON-lines file, one row per question: {"id": ..., "lines": [pattern, ...]}.
#                      This is the format of the kit's "lines" provider, so it is used with
#                        python -m sumqa.run --context lines --lines <out> ...
#
#   A PATTERN is one line "SubjectClass → property → ObjectClass" (or "→ datatype" for literal values),
#   e.g.  orkgc:Paper → orkgp:P31 → orkgc:Contribution
#
#   Ranking: every pattern is turned into a small "document" made of the names of its classes and its
#   property. BM25 (the same scoring the kit's retrieval baseline uses) scores these documents against
#   the question. Two orders are available:
#     default    : best BM25 score first; patterns that match no word of the question follow, most
#                  frequent first.
#     --weighted : score = log(1 + count) * (1 + BM25), so frequency and text match are mixed.
#   Selection: first ONE pattern per property (diversity), then, if there is budget left, the rest.
# =====================================================================================================

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

# Make the kit's package `sumqa` importable: the kit folder is next to this script's folder
# (parents[0] is this script's folder, parents[1] the folder above it, which contains kit/).
KIT = Path(__file__).resolve().parents[1] / "kit"
sys.path.insert(0, str(KIT))
# Reuse the kit's helpers, so the output is consistent with the rest of the pipeline:
#   read_jsonl / write_jsonl  read and write JSON-lines files
#   shorten                   full IRI -> prefixed name, e.g. http://orkg.org/orkg/class/Paper -> orkgc:Paper
#   BM25, _words              the kit's BM25 scorer and its tokenizer (splits camelCase, lower-cases)
#   count_tokens, COUNTER     the same token counter run.py uses for the budget, and its name
from sumqa.common import read_jsonl, shorten, write_jsonl
from sumqa.context import BM25, _words
from sumqa.tokens import COUNTER, count_tokens


def local(iri):
    """The last part of an IRI, after the final '/', '#' or ':' (e.g. .../class/Paper -> "Paper").
    Note: for ORKG predicates this is an id such as "P31", not a readable label."""
    return re.split(r"[/#:]", iri.rstrip("/"))[-1]


# Stop words: very common words that carry no meaning for matching ("what", "the", "of", ...).
# They are dropped from both the questions and the pattern documents.
STOP = set("a an and are as at be by can do does for from has have how i in is it list me of on or please show that the their this to was were what when where which who with".split())


def terms(text):
    """Turn a text into the words used for matching: tokenize, drop stop words, and reduce simple
    plurals to the singular, so "papers" in a question matches the class "Paper"."""
    for w in _words(text):
        if w in STOP:
            continue
        # "studies" -> "study" (only for words longer than 4 letters)
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        # "papers" -> "paper", but not words like "class", "corpus" or "analysis"
        elif w.endswith("s") and len(w) > 3 and not w.endswith(("ss", "us", "is")):
            w = w[:-1]
        yield w


def patterns(summary):
    """Yield every pattern of the summary as (count, property, line shown to the LLM, words for BM25)."""
    # Lookup: node id -> its list of classes (for ABSTAT, one minimal class, or [] if untyped).
    nodes = {n["id"]: n["classes"] for n in summary["nodes"]}
    # Add up counts per pattern key (source node, property, target node, datatype), in case the same
    # pattern appears more than once in the file.
    counts = defaultdict(int)
    # Object patterns (edges): the object is another node, there is no datatype.
    for e in summary.get("edges", []):
        counts[e["source"], e["property"], e["target"], None] += e.get("count", 0)
    # Literal patterns (attributes): there is no target node; the object is a datatype such as xsd:string.
    for a in summary.get("attributes", []):
        counts[a["node"], a["property"], None, a.get("datatype")] += a.get("count", 0)
    for (src, prop, dst, dtype), count in counts.items():
        left = nodes[src]                                   # classes of the subject
        right = nodes[dst] if dst is not None else []       # classes of the object (none for literals)
        # Readable names; a node without classes is written as "untyped".
        subject = ", ".join(map(shorten, left)) or "untyped"
        obj = ", ".join(map(shorten, right)) or "untyped"
        # For a literal pattern the object is its datatype (or just "literal" if the datatype is unknown).
        if dst is None:
            obj = shorten(dtype) if dtype else "literal"
        # The line the LLM will see, e.g. "orkgc:Paper → orkgp:P31 → orkgc:Contribution".
        line = f"{subject} → {shorten(prop)} → {obj}"
        # The "document" BM25 matches against the question: the short names of the classes and the
        # property, e.g. "Paper P31 Contribution" (the datatype is not included).
        words = " ".join(local(i) for i in [*left, prop, *right])
        yield count, prop, line, words


class PatternIndex:
    """All patterns of one summary, prepared once, so each question can be answered quickly."""

    def __init__(self, summary):
        # Stable order breaks BM25 ties by count, including zero-match questions.
        # Sort: most frequent first; ties broken by property, then by line text, so every run gives
        # the same order. From here on, a pattern is identified by its position i in this order,
        # so a smaller i means a more frequent pattern.
        rows = sorted(patterns(summary), key=lambda r: (-r[0], r[1], r[2]))
        if not rows:
            raise ValueError("No edges or attributes in the summary")
        # For each pattern keep (property, line, cost). The cost is the line's tokens + 1 for the
        # newline, the same way the kit's cut_to_budget counts a line.
        self.rows = [(p, line, count_tokens(line) + 1) for _, p, line, _ in rows]
        # "Support" = log(1 + count): the frequency of the pattern, compressed with a logarithm so that
        # huge counts do not completely dominate. Used only by the --weighted order.
        self.support = [math.log1p(c) for c, _, _, _ in rows]
        # The cheapest line. Once the remaining budget is below it, no other line can fit.
        self.min_cost = min(cost for _, _, cost in self.rows)
        # Build the kit's BM25 index over the pattern documents (after the same stop-word and plural
        # processing as the questions).
        index = BM25([" ".join(terms(doc)) for _, _, _, doc in rows])
        # Precompute the kit's BM25 contribution for each term once per graph.
        # The kit's BM25.scores() loops over ALL patterns for every question, which is slow with
        # thousands of patterns and hundreds of questions. Instead, for every word, store the list of
        # patterns that contain it with the BM25 weight that word gives them ("postings", as in a search
        # engine). The formula below is the same one used inside BM25.scores():
        #   weight = idf(word) * f * (k1 + 1) / (f + k1 * (1 - b + b * doc_length / average_length))
        # where f is how many times the word appears in the pattern document.
        self.postings = defaultdict(list)
        for i, tf in enumerate(index.tf):
            # The length-normalisation part, which depends only on the pattern (`or 1` avoids dividing by 0).
            norm = index.k1 * (1 - index.b + index.b * len(index.docs[i]) / (index.avg or 1))
            for term, f in tf.items():
                weight = index.idf[term] * f * (index.k1 + 1) / (f + norm)
                self.postings[term].append((i, weight))

    def select(self, question, budget, weighted=False):
        """Return the pattern lines for one question, best first, within `budget` tokens."""
        # BM25 score of every pattern that shares at least one word with the question: add up the
        # precomputed weights of the question's words. Patterns with no common word get no entry.
        scores = defaultdict(float)
        for word in terms(question):
            for i, weight in self.postings.get(word, ()):
                scores[i] += weight
        if weighted:
            # Give frequent patterns a chance when their names are absent from the question.
            # Rank ALL patterns by log(1 + count) * (1 + BM25). A pattern with no match keeps its
            # frequency score (1 + 0), so frequent patterns can still be chosen. Python's sort is
            # stable, so equal scores keep the frequency order of self.rows.
            order = sorted(range(len(self.rows)),
                           key=lambda i: -self.support[i] * (1 + scores.get(i, 0)))
        else:
            # Default: matched patterns first, highest BM25 score first (ties: more frequent first) ...
            order = sorted(scores, key=lambda i: (-scores[i], i))
            # ... then all the patterns that matched nothing, in frequency order.
            order.extend(i for i in range(len(self.rows)) if i not in scores)
        # lines = chosen lines (in order), seen = properties already used, used = lines already chosen.
        lines, seen, used = [], set(), set()
        # Two passes over the same order:
        #   diverse=True  : take at most ONE pattern per property, so the budget covers many properties
        #                   instead of many variants of the same property.
        #   diverse=False : if budget is left, fill it with the remaining patterns in the same order.
        for diverse in (True, False):
            for i in order:
                prop, line, cost = self.rows[i]
                # Skip a line that does not fit, that was already chosen, or (first pass only) whose
                # property already has a line. A line that does not fit is skipped, not a stop: a
                # shorter line further down may still fit.
                if cost > budget or line in used or (diverse and prop in seen):
                    continue
                lines.append(line)
                used.add(line)
                seen.add(prop)
                budget -= cost
                # Stop as soon as not even the cheapest line could fit any more.
                if budget < self.min_cost:
                    return lines
        return lines


def main():

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bench", "summary", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--budget", type=int, default=1000)
    parser.add_argument("--weighted", action="store_true", help="Rank by (1 + BM25) * log(1 + count)")
    args = parser.parse_args()
    if args.budget <= 0:
        parser.error("Budget must be positive")
    # Load the summary and build the index once; it is then reused for every question.
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    index = PatternIndex(summary)
    # One output row per benchmark question. This is a generator (round brackets): the rows are
    # computed one at a time while they are written, not all kept in memory.
    rows = ({"id": q["id"], "lines": index.select(q["question"], args.budget, args.weighted)}
            for q in read_jsonl(args.bench))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    # Safe write: write to a temporary folder next to the output first, then move the finished file
    # into place in one step, so a crash never leaves a half-written output file.
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        path = Path(tmp) / "contexts.jsonl"
        n = write_jsonl(path, rows)                 # returns how many rows were written
        if not n:
            parser.error("Empty benchmark")
        path.replace(args.out)
    # Report: number of contexts, output file, token counter used and budget.
    print(f"{n} contexts -> {args.out} ({COUNTER}, budget {args.budget})")


if __name__ == "__main__":
    main()
