"""Rank ABSTAT patterns using only the summary JSON and question text."""
import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

KIT = Path(__file__).resolve().parents[1] / "kit"
sys.path.insert(0, str(KIT))
from sumqa.common import read_jsonl, shorten, write_jsonl
from sumqa.context import BM25, _words
from sumqa.tokens import COUNTER, count_tokens


def local(iri):
    return re.split(r"[/#:]", iri.rstrip("/"))[-1]


STOP = set("a an and are as at be by can do does for from has have how i in is it list me of on or please show that the their this to was were what when where which who with".split())


def terms(text):
    for w in _words(text):
        if w in STOP:
            continue
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        elif w.endswith("s") and len(w) > 3 and not w.endswith(("ss", "us", "is")):
            w = w[:-1]
        yield w


def patterns(summary):
    nodes = {n["id"]: n["classes"] for n in summary["nodes"]}
    counts = defaultdict(int)
    for e in summary.get("edges", []):
        counts[e["source"], e["property"], e["target"], None] += e.get("count", 0)
    for a in summary.get("attributes", []):
        counts[a["node"], a["property"], None, a.get("datatype")] += a.get("count", 0)
    for (src, prop, dst, dtype), count in counts.items():
        left = nodes[src]
        right = nodes[dst] if dst is not None else []
        subject = ", ".join(map(shorten, left)) or "untyped"
        obj = ", ".join(map(shorten, right)) or "untyped"
        if dst is None:
            obj = shorten(dtype) if dtype else "literal"
        line = f"{subject} → {shorten(prop)} → {obj}"
        words = " ".join(local(i) for i in [*left, prop, *right])
        yield count, prop, line, words


class PatternIndex:
    def __init__(self, summary):
        # Stable order breaks BM25 ties by count, including zero-match questions.
        rows = sorted(patterns(summary), key=lambda r: (-r[0], r[1], r[2]))
        if not rows:
            raise ValueError("No edges or attributes in the summary")
        self.rows = [(p, line, count_tokens(line) + 1) for _, p, line, _ in rows]
        self.support = [math.log1p(c) for c, _, _, _ in rows]
        self.min_cost = min(cost for _, _, cost in self.rows)
        index = BM25([" ".join(terms(doc)) for _, _, _, doc in rows])
        # Precompute the kit's BM25 contribution for each term once per graph.
        self.postings = defaultdict(list)
        for i, tf in enumerate(index.tf):
            norm = index.k1 * (1 - index.b + index.b * len(index.docs[i]) / (index.avg or 1))
            for term, f in tf.items():
                weight = index.idf[term] * f * (index.k1 + 1) / (f + norm)
                self.postings[term].append((i, weight))

    def select(self, question, budget, weighted=False):
        scores = defaultdict(float)
        for word in terms(question):
            for i, weight in self.postings.get(word, ()):
                scores[i] += weight
        if weighted:
            # Give frequent patterns a chance when their names are absent from the question.
            order = sorted(range(len(self.rows)),
                           key=lambda i: -self.support[i] * (1 + scores.get(i, 0)))
        else:
            order = sorted(scores, key=lambda i: (-scores[i], i))
            order.extend(i for i in range(len(self.rows)) if i not in scores)
        lines, seen, used = [], set(), set()
        for diverse in (True, False):
            for i in order:
                prop, line, cost = self.rows[i]
                if cost > budget or line in used or (diverse and prop in seen):
                    continue
                lines.append(line)
                used.add(line)
                seen.add(prop)
                budget -= cost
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
    summary = json.loads(args.summary.read_text(encoding="utf-8"))
    index = PatternIndex(summary)
    rows = ({"id": q["id"], "lines": index.select(q["question"], args.budget, args.weighted)}
            for q in read_jsonl(args.bench))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as tmp:
        path = Path(tmp) / "contexts.jsonl"
        n = write_jsonl(path, rows)
        if not n:
            parser.error("Empty benchmark")
        path.replace(args.out)
    print(f"{n} contexts -> {args.out} ({COUNTER}, budget {args.budget})")


if __name__ == "__main__":
    main()
