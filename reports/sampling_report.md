# Sampling Report

当前实验使用 paper_subset / sampled_full 分层用户抽样模式，保留全量课程与课程知识图谱，但不是全量 199,199 用户实验。

- raw_users: `199199`
- sampled_users: `10000`
- raw_interactions: `682753`
- sampled_interactions: `34412`
- raw_courses: `706`
- retained_courses: `706`
- raw_kg_edges: `696062`
- retained_kg_edges: `32931`
- sample_strategy: `stratified_user`
- sample_frac: `0.33`
- sample_max_users: `10000`
- sample_seed: `2026`
- keep_all_courses: `True`
- keep_all_course_kg: `True`
- cold 原始用户数: `103776`
- cold 抽样用户数: `5210`
- few 原始用户数: `72056`
- few 抽样用户数: `3617`
- medium 原始用户数: `18320`
- medium 抽样用户数: `920`
- warm 原始用户数: `5047`
- warm 抽样用户数: `253`
- train interactions: `19622`
- valid interactions: `4790`
- test interactions: `10000`
- course coverage: `0.913598`
- interaction retention ratio: `0.050402`
- filtered_out_users: `0`
- filtered_out_interactions: `0`
- filter_rules: `drop duplicate student-course pairs; keep users with at least 2 interactions for leave-one-out split`

说明：抽样以 user_id 为单位完成，未随机抽 interaction 行；被抽中用户的完整交互序列在抽样阶段被保留，随后重新执行 train / valid / test 划分。
