# CS562-SumQA-Group2

All 14 runs use Qwen2.5-Coder 7B (M1) with three examples per prompt. [Results CSV](kit/results/results.csv)

## ORKG / SciQA

### No-context baseline

| Method     | Fully correct | Partially correct | Accuracy | Macro F1 | Empty answers | Query errors |
| ---------- | ------------- | ----------------- | -------- | -------- | ------------- | ------------ |
| No context | 218/463       | 76                | 47.08%   | 53.69%   | 81            | 42           |

### 500 context tokens

| Method          | Fully correct | Partially correct | Accuracy   | Macro F1   | Empty answers | Query errors |
| --------------- | ------------- | ----------------- | ---------- | ---------- | ------------- | ------------- |
| Ontology        | 248/463       | 82                | 53.56%     | 60.48%     | 118           | 11            |
| BM25 retrieval  | 256/463       | 66                | 55.29%     | 63.13%     | 95            | 31            |
| ABSTAT          | 245/463       | 83                | 52.92%     | 60.00%     | 116           | 11            |
| Type-based      | 245/463       | 83                | 52.92%     | 60.00%     | 118           | 5             |
| ABSTAT-BM25     | --            | --                | --         | --         | --            | --           |

### 1,000 context tokens

| Method          | Fully correct | Partially correct | Accuracy   | Macro F1   | Empty answers | Query errors |
| --------------- | ------------- | ----------------- | ---------- | ---------- | ------------- | ------------- |
| Ontology        | 249/462       | 73                | 53.90%     | 60.37%     | 113           | 21            |
| BM25 retrieval  | 252/463       | 73                | 54.43% | 62.88% | 95            | 32            |
| ABSTAT | 249/463       | 83                | 53.78%     | 60.87%     | 110           | 4             |
| Type-based      | 248/463       | 84                | 53.56%     | 60.66%     | 117           | 1             |
| ABSTAT-BM25     | --            | --                | --         | --         | --            | --           |

The ontology run skipped `sciqa-AQ0437`. Its scores cover 462 of the 463 benchmark questions.

### 2,000 context tokens

| Method          | Fully correct | Partially correct | Accuracy   | Macro F1   | Empty answers | Query errors |
| --------------- | ------------- | ----------------- | ---------- | ---------- | ------------- | ------------- |
| Ontology        | --            | --                | --         | --         | --            | --            |
| BM25 retrieval  | 250/463       | 84                | 54.00%     | 63.20%     | 99            | 25            |
| ABSTAT          | 250/463       | 85                | 54.00%     | 61.45%     | 96            | 0             |
| Type-based      | 250/463       | 86                | 54.00%     | 61.47%     | 117           | 3             |
| ABSTAT-BM25     | --            | --                | --         | --         | --            | --           |

## DBLP / DBLP-QuAD

### 1,000 context tokens

| Method | Fully correct | Partially correct | Accuracy | Macro F1 | Empty answers | Query errors |
| --- | --- | --- | --- | --- | --- | --- |
| BM25 retrieval | 102/270 | 14 | 37.78% | 40.26% | 73 | 5 |
| ABSTAT-BM25 | 102/270 | 12 | 37.78% | 40.14% | 70 | 8 |
