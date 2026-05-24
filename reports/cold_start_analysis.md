# 冷启动分析

- 纯协同过滤依赖历史邻居与共学边；历史交互为零或极少时图分数区分度不足。
- LLM 画像与课程语义可把兴趣、职业目标和文本知识点直接放入召回查询，补充历史行为缺口。
- 语义与结构对齐让课程语义表示靠近协同行为表示，冷启动时语义召回的候选更容易进入结构排序空间。
- `observed_zero_or_one` 是训练历史至多一条的观察分组，不等于严格零历史。
- `simulated_zero_history` 会为测试用户建立无历史 synthetic user；由于 MOOCCube 无真实兴趣字段，本报告用训练课程标题构造模拟兴趣文本，属于模拟冷启动。
- quick 结果仅用于 smoke test；fallback backend 不代表最终实验。
- 最终论文结果需要安装 torch、scikit-learn、sentence-transformers 后 full 运行。
