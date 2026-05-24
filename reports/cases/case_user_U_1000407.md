# Case Study: U_1000407

## 1. 学生基本信息
- group: `simulated_zero_history`
- profile_source: `simulated_zero_history/processed_profile`
- history_courses: `0`

## 2. 结构化学生画像
```json
{}
```

## 3. 候选召回来源
- semantic_candidates: `15`
- graph_candidates: `0`
- popularity_candidates: `0`

## 4. Top-N 候选课程及来源
| course_id | sources |
|---|---|
| `C_course-v1:XAAU+20180411001+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+80590952X+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+THU201602+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+40260173X+2019_T1` | semantic |
| `C_course-v1:xuetangX+MOOC102+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+00510888X+2019_T1` | semantic |
| `C_course-v1:HEBUT+20180207002+2019_T1` | semantic |
| `C_course-v1:MITx+15_390x_1+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+60610231_p1+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+THU00001X+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+30260032X_+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+10620204X+2019_T1` | semantic |
| `C_course-v1:SCUT+SM001+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+10610224X+2019_T1` | semantic |
| `C_course-v1:TsinghuaX+44100343X+2019_T1` | semantic |

## 5. 重排序特征表
| course | semantic | graph | prereq | popularity | tag_overlap | difficulty | teacher | final | sources |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 毛泽东思想和中国特色社会主义理论体系概论（2019春） | 0.500 | 0.500 | 0.000 | 0.096 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.435 | semantic |
| 创业启程（2019春） | 0.500 | 0.500 | 0.000 | 0.019 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.375 | semantic |
| Web前端攻城狮（2019春） | 0.500 | 0.500 | 0.000 | 0.014 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.371 | semantic |
| 马克思主义基本原理（2019春） | 0.500 | 0.500 | 0.000 | 0.013 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.370 | semantic |
| 决胜移动互联网：创业者的商业模式课（2019春） | 0.500 | 0.500 | 0.000 | 0.011 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.369 | semantic |
| 创业101：你的客户是谁？（2019春） | 0.500 | 0.500 | 0.000 | 0.005 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.364 | semantic |
| 公共危机管理（2019春） | 0.500 | 0.500 | 0.000 | 0.005 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.364 | semantic |
| 企业战略管理（2019春） | 0.500 | 0.500 | 0.000 | 0.003 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.363 | semantic |
| e时代的教与学——慕课引发的混合式教学（2019春） | 0.500 | 0.500 | 0.000 | 0.002 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.362 | semantic |
| 水彩（2019春） | 0.500 | 0.500 | 0.000 | 0.001 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.362 | semantic |
| MEMS与微系统（2019春） | 0.500 | 0.500 | 0.000 | 0.001 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.362 | semantic |
| 数字集成电路分析与设计（2019春） | 0.500 | 0.500 | 0.000 | 0.001 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.362 | semantic |
| 工程职业伦理（2019春） | 0.500 | 0.500 | 0.000 | 0.001 | 0.000 | 1.000 | 0.450 (heuristic_teacher) | 0.362 | semantic |
| 创新材料学（2019春） | 0.500 | 0.500 | 0.500 | 0.002 | 0.000 | 1.000 | 0.500 (heuristic_teacher) | 0.290 | semantic |
| 《统万城》导读(2019春) | 0.500 | 0.500 | 0.500 | 0.001 | 0.000 | 1.000 | 0.500 (heuristic_teacher) | 0.289 | semantic |

## 6. 最终 Top-K 推荐
| rank | course | final_score |
|---:|---|---:|
| 1 | 毛泽东思想和中国特色社会主义理论体系概论（2019春） | 0.435 |
| 2 | 创业启程（2019春） | 0.375 |
| 3 | Web前端攻城狮（2019春） | 0.371 |
| 4 | 马克思主义基本原理（2019春） | 0.370 |
| 5 | 决胜移动互联网：创业者的商业模式课（2019春） | 0.369 |

## 7. 推荐解释
- 课程 `毛泽东思想和中国特色社会主义理论体系概论（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.500，graph_score=0.500，prereq_score=0.000，difficulty_match=1。
- 课程 `创业启程（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.500，graph_score=0.500，prereq_score=0.000，difficulty_match=1。
- 课程 `Web前端攻城狮（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.500，graph_score=0.500，prereq_score=0.000，difficulty_match=1。
- 课程 `马克思主义基本原理（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.500，graph_score=0.500，prereq_score=0.000，difficulty_match=1。
- 课程 `决胜移动互联网：创业者的商业模式课（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.500，graph_score=0.500，prereq_score=0.000，difficulty_match=1。

## 8. 简短分析
该案例展示了语义召回、图召回和热门补齐进入同一候选池后，由 MLP reranker 基于真实特征完成排序；解释仅引用已记录的排序证据。
