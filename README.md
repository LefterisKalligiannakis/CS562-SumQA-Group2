# CS562-SumQA-Group2

## ORKG / SciQA (Qwen2.5-Coder 7B) 

All runs (M1) Qwen2.5-Coder 7B [Results CSV](kit/results/results_B.csv)

### No-context baseline

| Method     | Fully correct | Partially correct | Accuracy | Macro F1 | Empty answers | Query errors |
| ---------- | ------------- | ----------------- | -------- | -------- | ------------- | ------------ |
| No context | 218/463       | 76                | 47.08%   | 53.69%   | 81            | 42           |

### 500 context tokens

| Method          | Fully correct | Partially correct | Accuracy   | Macro F1   | Empty answers | Syntax errors |
| --------------- | ------------- | ----------------- | ---------- | ---------- | ------------- | ------------- |
| Ontology        | 248/463       | 82                | 53.56%     | 60.48%     | 118           | 11            |
| BM25 retrieval  | 256/463       | 66                | 55.29%     | 63.13%     | 95            | 31            |
| ABSTAT          | 245/463       | 83                | 52.92%     | 60.00%     | 116           | 11            |
| Type-based      | 245/463       | 83                | 52.92%     | 60.00%     | 118           | 5             |

### 1,000 context tokens

| Method          | Fully correct | Partially correct | Accuracy   | Macro F1   | Empty answers | Syntax errors |
| --------------- | ------------- | ----------------- | ---------- | ---------- | ------------- | ------------- |
| Ontology        | 249/462       | 73                | 53.90%     | 60.37%     | 113           | 21            |
| BM25 retrieval  | 252/463       | 73                | 54.43% | 62.88% | 95            | 32            |
| ABSTAT | 249/463       | 83                | 53.78%     | 60.87%     | 110           | 4             |
| Type-based      | 248/463       | 84                | 53.56%     | 60.66%     | 117           | 1             |

The ontology run skipped `sciqa-AQ0437`. Its scores cover 462 of the 463 benchmark questions.

### 2,000 context tokens

| Method          | Fully correct | Partially correct | Accuracy   | Macro F1   | Empty answers | Syntax errors |
| --------------- | ------------- | ----------------- | ---------- | ---------- | ------------- | ------------- |
| Ontology        | --            | --                | --         | --         | --            | --            |
| BM25 retrieval  | 250/463       | 84                | 54.00%     | 63.20%     | 99            | 25            |
| ABSTAT | --            | --                | --         | --         | --            | --            |
| Type-based      | --            | --                | --         | --         | --            | --            |

