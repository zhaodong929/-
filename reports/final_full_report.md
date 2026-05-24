# LLM-SKGRec Full Experiment Report

## 1. 实验运行摘要
- requested_report_mode: `paper_subset`
- manifest_mode: `paper_subset`
- data_hash: `00ee48c5cbae1919d555f95847791944eac3a84859dd430b112f1a7944b2ce77`
- embedding_model: `text-embedding-v4`
- embedding_backend: `aliyun_dashscope:text-embedding-v4`
- embedding_dim: `1024`
- cheap_model: `qwen3.6-flash`
- strong_model: `qwen3.6-plus-2026-04-02`
- llm_api_enabled: `True`
- fallback_used: `False`
- remote_teacher_samples: `1003`
- heuristic_teacher_samples: `38241`
- remote_teacher_coverage: `0.0256`
- best_beta: `0.0`
- semantic_weight: `0.7`
- graph_weight: `0.30000000000000004`
- kg_weight: `0.1`
- pairwise_lambda: `0.2`
- paper_readiness: 当前结果基于分层抽样用户子集，不是全量 199,199 用户实验；可作为毕设论文主实验候选，但论文中必须说明抽样策略。

- subset_label: `paper main subset (10000 users)`
- `tuning subset (2000 users)` is only a tuning validation and must not be described as the 10000-user paper main experiment.
- `paper main subset (10000 users)` can be used as a paper main subset candidate after baseline provenance validation.

### Baseline Reuse
- baseline results reused from previous paper_subset run
- reranker / teacher / safe fusion results regenerated in current run
- only_methods: `llm_skgrec, safe_fusion_llm_skgrec`

> **当前结果基于 paper_subset / sampled_full 分层用户抽样实验，不是全量 199,199 用户实验。课程、课程文本、课程 embedding 和课程知识图谱尽量保留全量；用户侧默认抽样 10,000 人。**

### Sampling Report 摘要
- sample_strategy: `stratified_user`
- sample_frac: `0.33`
- sample_max_users: `10000`
- sample_seed: `2026`
- raw_users: `199199`
- sampled_users: `10000`
- raw_interactions: `682753`
- sampled_interactions: `34412`
- keep_all_courses: `True`
- keep_all_course_kg: `True`
- 所有模型在同一个抽样后的 train / valid / test 上公平比较。

## 2. 数据集统计
- 课程数: `706`
- 学生数: `10000`
- 交互数: `34412`
- train/valid/test: `19622` / `4790` / `10000`
- KG 边数: `38504`
- concept prerequisite 边数: `197`

## 3. 主实验结果
- 主实验表: [table_main_results.md](tables/table_main_results.md)
- 主实验图: `reports/figures/fig_main_ndcg_at_k.png`, `fig_main_recall_at_k.png`, `fig_main_mrr_at_k.png`
- 当前 NDCG@10 最优模型: `Safe-Fusion LLM-SKGRec`，NDCG@10=`0.242624`。
- LLM-SKGRec 相对 `LightGCN`: Recall@10 `21.2324`%, NDCG@10 `40.657`%, MRR@10 `53.9966`%。
- LLM-SKGRec 相对 `Semantic Embedding`: Recall@10 `51.9408`%, NDCG@10 `37.3413`%, MRR@10 `30.087`%。
- LLM-SKGRec 相对 `LightGCN + Semantic`: Recall@10 `7.1086`%, NDCG@10 `5.8557`%, MRR@10 `5.2906`%。
- 若提升为负，说明当前 split 或 teacher 覆盖下完整模型未优于该 baseline，论文中必须如实解释。

## 4. 消融实验
- 消融表: [table_ablation_results.md](tables/table_ablation_results.md)
- 消融图: `fig_ablation_ndcg10.png`, `fig_ablation_drop.png`
- Full LLM-SKGRec NDCG@10=`0.158277`。
- 当前下降最大的变体: `w/o KG`，NDCG@10 drop=`0.030083`。
- 异常/需解释: `w/o LLM Profile, w/o Contrastive, Graph Only` 高于 Full，不能强行解释为对应模块有效；可能原因包括抽样分布、权重设置、teacher 覆盖不足或模块组合权重未调优。

## 5. 冷启动实验
- 冷启动表: [table_cold_start_results.md](tables/table_cold_start_results.md)
- 冷启动图: `fig_cold_start_recall10.png`, `fig_cold_start_ndcg10.png`, `fig_cold_start_mrr10.png`
- `simulated_zero_history` 属于模拟零历史场景；若无真实兴趣字段，不能写成真实零历史画像。
- LLM 学生画像缓解冷启动论点: 部分支持但不充分：LLM-SKGRec NDCG@10=0.002103 高于 LightGCN=0.000000，但未超过 Semantic Embedding，Semantic Embedding=0.003333。

## 6. 课程合理性分析
- 图表包括 `fig_prereq_pass.png`, `fig_concept_coverage.png`, `fig_coverage.png`, `fig_diversity.png`（仅在对应指标存在时生成）。
- 教育推荐除了准确率，也需要关注先修概念、知识覆盖、课程覆盖和多样性。

## 7. 教师蒸馏分析
- remote teacher score rows: `1003`
- heuristic teacher score rows: `38241`
- qwen3.6-plus teacher 只应作为离线子集教师信号；在线排序由 MLP reranker 完成。
- 教师蒸馏图表包括 `fig_teacher_source_ratio.png`, `fig_teacher_score_distribution.png`, `fig_reranker_loss.png`。

## 8. 成本感知 API 分析
- API summary mode: `paper_subset`
- cheap_model calls: `unknown`
- strong_model calls: `unknown`
- fallback count: `unknown`
- 分层路由避免对全量 user × candidate 盲目调用 qwen3.6-plus，更适合可控实验和部署。

## 9. 推荐案例分析
- [case_user_U_1000407.md](cases/case_user_U_1000407.md)
- [case_user_U_10005847.md](cases/case_user_U_10005847.md)
- [case_user_U_10016927.md](cases/case_user_U_10016927.md)
- [case_user_U_10017076.md](cases/case_user_U_10017076.md)
- [case_user_U_10017973.md](cases/case_user_U_10017973.md)

## 10. 结论
- 当前结果基于分层抽样用户子集，不是全量 199,199 用户实验；可作为毕设论文主实验候选，但论文中必须说明抽样策略。
- 如果当前为 api_quick，只能说明 API 链路、缓存、预算和小样本 smoke test 已通过。
- 如果当前为 paper_subset/sampled_full，可作为毕设主实验候选，但必须在论文中说明分层用户抽样。
- 如果需要全量用户结果，下一步应运行 algorithm_full/full 并重新生成本报告。
