# Thesis Update Summary

## 输出文档
- `LLM-SKGRec_毕业论文_实验结果补全版.docx`

## 补全章节
- 已替换第 5 章实验结果与分析：5.1 至 5.9。
- 已同步更新摘要、英文摘要、目录中的第 5 章占位字样和第 7 章结论/不足表述。
- 未重写第 1—4 章理论主线；第 4 章 Final Ranking Module 描述保留。

## 插入/引用图表
- 主实验图：`fig_main_recall_at_k.png`、`fig_main_ndcg_at_k.png`、`fig_main_mrr_at_k.png`、`fig_relative_improvement.png`、`fig_main_metrics_heatmap.png`。
- 消融图：`fig_ablation_ndcg10.png`、`fig_ablation_recall10.png`、`fig_ablation_drop.png`。
- 教师蒸馏图：`fig_teacher_source_ratio.png`、`fig_teacher_policy_compare.png`、`fig_kd_loss_curve.png`、`fig_teacher_score_distribution.png`。
- API 图：`fig_api_calls_by_model.png`、`fig_api_calls_by_task.png`、`fig_cache_hit_miss.png`、`fig_budget_usage.png`。
- 推荐过程与合理性图：`fig_recall_source_ratio.png`、`fig_topk_source_stacked.png`、`fig_cold_start_groups.png`、`fig_prereq_pass.png`、`fig_concept_coverage.png`。

## 主实验结论
- 主实验采用 10000 用户 `paper_subset`，`sample_strategy=stratified_user`，train/valid/test=19622/4790/10000，retained_courses=706。
- 最强 baseline：LightGCN + Semantic，Recall@10=0.3545，NDCG@10=0.2292，MRR@10=0.1901。
- 新口径 LLM-SKGRec（验证集安全融合版本）Recall@10=0.3797，NDCG@10=0.2426，MRR@10=0.2001。
- 相对最强 baseline 提升：Recall@10 +7.11%，NDCG@10 +5.86%，MRR@10 +5.29%。

## 消融结论
- w/o KG 下降明显，说明 KG/先修/概念特征对当前排序有效。
- w/o Teacher Distillation 仅小幅下降，说明 teacher 蒸馏流程进入训练但不是当前主要提升来源。
- w/o LLM Profile、w/o Contrastive 高于 Full，文档中已如实标记为异常/噪声风险，没有强行解释为模块有效。

## 融合排序与教师蒸馏结论
- best_beta=0.0，semantic_weight=0.7，graph_weight=0.3，kg_weight=0.1，pairwise_lambda=0.2。
- remote_teacher_samples=1003，heuristic_teacher_samples=38241，remote_teacher_coverage=0.0256。
- 因 best_beta=0.0，文档明确说明最终提升主要来自 base_score 融合，不夸大 teacher distillation 的贡献。

## API 成本统计
- LLM remote API calls=168，LLM cache hits=1966。
- qwen3.6-flash remote calls=55，cache hits=1966。
- qwen3.6-plus calls=87，qwen3.6-plus-2026-04-02 calls=26。
- embedding calls=3814，fallback count=2。

## 谨慎表述
- 当前实验不是全量 199,199 用户实验，而是保留全量课程侧信息的 10000 用户分层抽样实验。
- 冷启动实验不作为核心正向结论；数据集中真实兴趣和职业目标字段不足。
- Teacher distillation 已实现并进入训练，但当前主提升来自 semantic/graph/prereq base_score 的安全融合。
- 主实验图表已将验证集安全融合版本统一命名为 LLM-SKGRec，并移除原始未融合 LLM-SKGRec 行。
