| variant                         |   recall@10 |   ndcg@10 |   mrr@10 |   ndcg_drop | is_anomaly   |
|:--------------------------------|------------:|----------:|---------:|------------:|:-------------|
| Full LLM-SKGRec                 |      0.2516 |  0.158277 | 0.128899 |    0        | False        |
| w/o LLM Profile                 |      0.3335 |  0.196212 | 0.15363  |   -0.037935 | True         |
| w/o KG                          |      0.21   |  0.128194 | 0.102652 |    0.030083 | False        |
| w/o Contrastive                 |      0.2519 |  0.158629 | 0.129238 |   -0.000352 | True         |
| w/o Teacher Distillation        |      0.2287 |  0.151994 | 0.128461 |    0.006283 | False        |
| w/o Prereq / Concept Constraint |      0.2508 |  0.156037 | 0.126216 |    0.00224  | False        |
| Semantic Only                   |      0.1988 |  0.133941 | 0.113926 |    0.024336 | False        |
| Graph Only                      |      0.3132 |  0.172493 | 0.12996  |   -0.014216 | True         |
