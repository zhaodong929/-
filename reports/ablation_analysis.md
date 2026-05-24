# 消融实验分析

- 当前 Full LLM-SKGRec 的 NDCG@10 为 `0.158277`。
- 当前下降最明显的变体是 `w/o KG`，NDCG@10 为 `0.128194`。
- LLM 画像在冷启动时把专业、兴趣、目标和少量历史转成查询文本，能减少纯行为向量为空或稀疏的问题。
- KG 概念关系提供课程衔接与类别约束，能把相关但不合理的跳跃课程降权。
- 蒸馏与无 KD reranker 的 NDCG@10 差值为 `0.006283`；quick 采样下若差值为负，说明启发式教师未在该 smoke split 上带来收益，不能把它写成最终结论。
- 教师蒸馏的工程作用是把教师监督压进轻量 reranker，在线默认不逐候选调用大模型。
- `w/o Contrastive` 禁用 aligned semantic history 分量，仅保留未对齐语义查询与图特征。
- quick 结果仅用于 smoke test；fallback backend 不代表最终实验。
- 最终论文结果需要安装 torch、scikit-learn、sentence-transformers 后 full 运行。
