# 最终实验摘要

- 数据规模：课程 706 门，训练交互 19622，验证交互 4790，测试交互 10000。
- 划分策略：优先按时间的用户 leave-one-out；无可用时间时使用固定随机种子的用户内划分。
- NDCG@10 最优模型：`Safe-Fusion LLM-SKGRec`，分数 `0.242624`。
- LLM-SKGRec 相比 LightGCN 的 NDCG@10 差值：`-0.004513`。
- LLM-SKGRec 相比 Semantic Embedding 的 NDCG@10 差值：`-0.008677`。

## 结果说明

- 主表中的指标来自当前数据和当前中间产物的真实排名输出。
- 当前模式 `paper_subset`：paper_subset/sampled_full 为分层用户抽样论文实验候选；quick/api_quick 仅用于 smoke test。
- 课程语义编码配置采用 `text-embedding-v4`，cheap 生成任务采用 `qwen3.6-flash`，strong 教师任务采用 `qwen3.6-plus-2026-04-02`。
- 语义层补充课程文本匹配，LightGCN 捕获共学结构，KG 特征和 soft concept constraint 改善课程衔接性。
- 教师缓存来源统计：`{'remote_llm_teacher': 906}`。`remote_llm_teacher` 表示 API 教师，`heuristic_teacher` 表示本地启发式教师。
- fallback backend 只用于可运行 smoke test，不代表最终实验 backend。
- paper_subset/sampled_full 结果必须在论文中说明分层抽样策略；full/algorithm_full 才是全量用户规模。
