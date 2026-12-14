# CS562-SumQA-Group2

All 23 runs use Qwen2.5-Coder 7B (M1) with three examples per prompt. [Results CSV](kit/results/results.csv)

## ORKG / SciQA

### No-context baseline

| Method | Fully correct | Partially correct | Accuracy | Macro F1 | Empty answers | Query errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No context | 218/463 | 76 | 47.08% | 53.69% | 81 | 42 |

### 500 context tokens

| Method | Fully correct | Partially correct | Accuracy | Macro F1 | Empty answers | Query errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontology | 248/463 | 82 | 53.56% | 60.48% | 118 | 11 |
| BM25 retrieval | 256/463 | 66 | 55.29% | 63.13% | 95 | 31 |
| ABSTAT | 245/463 | 83 | 52.92% | 60.00% | 116 | 11 |
| Type-based | 245/463 | 83 | 52.92% | 60.00% | 118 | 5 |
| ABSTAT Coverage | 249/463 | 79 | 53.78% | 60.93% | 82 | 5 |
| ABSTAT-BM25 | 239/463 | 83 | 51.62% | 58.74% | 129 | 4 |

ABSTAT-BM25 had one timeout on `sciqa-HQ0022`. It counts as a failed prediction with no query, separate from the four query errors.

### 1,000 context tokens

| Method | Fully correct | Partially correct | Accuracy | Macro F1 | Empty answers | Query errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontology | 249/462 | 73 | 53.90% | 60.37% | 113 | 21 |
| BM25 retrieval | 252/463 | 73 | 54.43% | 62.88% | 95 | 32 |
| ABSTAT | 249/463 | 83 | 53.78% | 60.87% | 110 | 4 |
| Type-based | 248/463 | 84 | 53.56% | 60.66% | 117 | 1 |
| ABSTAT Coverage | 250/463 | 81 | 54.00% | 61.07% | 93 | 1 |
| ABSTAT-BM25 | 238/463 | 80 | 51.40% | 58.32% | 132 | 7 |

The ontology run skipped `sciqa-AQ0437`. Its scores cover 462 of the 463 benchmark questions.

### 2,000 context tokens

| Method | Fully correct | Partially correct | Accuracy | Macro F1 | Empty answers | Query errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontology | 248/463 | 66 | 53.56% | 59.06% | 109 | 33 |
| BM25 retrieval | 250/463 | 84 | 54.00% | 63.20% | 99 | 25 |
| ABSTAT | 250/463 | 85 | 54.00% | 61.45% | 96 | 0 |
| Type-based | 250/463 | 86 | 54.00% | 61.47% | 117 | 3 |
| ABSTAT-BM25 | 242/463 | 86 | 52.27% | 59.59% | 126 | 4 |

## DBLP / DBLP-QuAD

### No-context baseline

| Method | Fully correct | Partially correct | Accuracy | Macro F1 | Empty answers | Query errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No context | 95/270 | 12 | 35.19% | 37.20% | 69 | 16 |

### 1,000 context tokens

| Method | Fully correct | Partially correct | Accuracy | Macro F1 | Empty answers | Query errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ontology | 104/270 | 13 | 38.52% | 40.64% | 66 | 7 |
| BM25 retrieval | 102/270 | 14 | 37.78% | 40.26% | 73 | 5 |
| ABSTAT Coverage | 105/270 | 15 | 38.89% | 41.65% | 55 | 8 |
| ABSTAT-BM25 | 102/270 | 12 | 37.78% | 40.14% | 70 | 8 |
