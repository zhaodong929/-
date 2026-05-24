# Reranker Fusion Report

- best_beta: `0.0`
- best_semantic_weight: `0.7`
- best_graph_weight: `0.300000`
- best_kg_weight: `0.1`
- base_score_name: `lightgcn_semantic_kg`
- validation_ndcg10: `0.230867`
- validation_recall10: `0.379958`
- validation_mrr10: `0.184933`
- validation_objective: `0.629318`
- test_ndcg10: `0.242624`
- mlp_only_result: `{"model": "LLM-SKGRec", "k": 10, "precision": 0.027039999999999998, "recall": 0.2704, "ndcg": 0.1679802906612928, "mrr": 0.13602781746031745, "hitrate": 0.2704, "coverage": 0.7634560906515581, "diversity": 0.5039777777777777, "concept_coverage": 0.31935999503514856}`
- fused_result: `{"model": "Safe-Fusion LLM-SKGRec", "k": 10, "precision": 0.03797, "recall": 0.3797, "ndcg": 0.24262363618398294, "mrr": 0.2001347619047619, "hitrate": 0.3797, "coverage": 0.9192634560906515, "diversity": 0.36198, "concept_coverage": 0.40735111382346095}`
