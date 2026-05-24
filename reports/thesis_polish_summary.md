# Thesis Polish Summary

## 输出文档
- `LLM-SKGRec_毕业论文_实验结果精简美化版.docx`

## 删除/移出正文的图
- `fig_main_metrics_heatmap`
- `fig_kd_loss_curve`
- `fig_teacher_score_distribution`
- `fig_teacher_policy_compare`
- `fig_cache_hit_miss`
- `fig_budget_usage`
- `fig_course_embedding_2d`
- `fig_kg_sample`
- `fig_cold_start_recall10`
- `fig_cold_start_ndcg10`
- `fig_cold_start_mrr10`
- 多余 API 细分图和完整 case study 图表

## 正文保留的图
- 图 5.1：`fig_main_core_metrics.png`
- 图 5.2：`fig_relative_improvement.png`
- 图 5.3：`fig_ablation_ndcg10.png`
- 图 5.4：`fig_ablation_drop.png`
- 图 5.5：`fig_fusion_weights.png`
- 图 5.6：`fig_api_calls_by_model.png`
- 图 5.7：`fig_recall_source_ratio.png`
- 图 5.8：`fig_prereq_pass.png`

## 术语替换策略
- 首次定义为“MOOCCube-10K 分层抽样实验集（系统实现中对应 paper_subset 模式）”。
- 后续正文使用“MOOCCube-10K”“10000 用户分层抽样实验集”“分层抽样实验设置”。
- `baseline` 改为“基线模型”；`Safe-Fusion/safe fusion/安全融合` 改为“最终融合排序”或“验证集融合排序”。
- `paper_subset` 仅保留在首次定义和表 5.1 的系统运行模式括号中。

## 主实验结论
- 主实验数值和核心结论未改变。
- LLM-SKGRec Recall@10=0.3797，NDCG@10=0.2426，MRR@10=0.2001。
- 相对 LightGCN + Semantic 提升：Recall@10 +7.11%，NDCG@10 +5.86%，MRR@10 +5.29%。

## 冷启动处理
- 删除正文冷启动图。
- 在 5.8 中保留谨慎说明：由于真实兴趣文本和职业目标字段不足，simulated zero-history 下 LLM 画像未形成稳定优势，因此不作为主要性能结论。

## 教师蒸馏谨慎表述
- 保留教师/融合统计表。
- 明确 best_beta=0.0，最终提升主要来自 semantic_score、graph_score、prerequisite_score 的基础排序融合。
- remote_teacher_samples=1003，heuristic_teacher_samples=38241，remote_teacher_coverage=0.0256。

## 公式处理
- 已将第 2 章与第 4 章中的 InfoNCE 公式段落替换为 Word OMML 数学对象样式，并居中显示。

## 视觉 QA 限制
- 本机未检测到 LibreOffice/soffice，无法使用 render_docx.py 完成 DOCX 页面级 PNG 渲染检查。
- 已完成结构校验、术语残留检查、测试和 Python 编译检查。
