# Case Study: U_10017076

## 1. 学生基本信息
- group: `cold_few`
- profile_source: `processed_profile`
- history_courses: `3`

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
| 毛泽东思想和中国特色社会主义理论体系概论（2019春） | 0.625 | 0.571 | 0.000 | 0.096 | 0.250 | 1.000 | 0.546 (heuristic_teacher) | 0.589 | semantic |
| Web前端攻城狮（2019春） | 0.650 | 0.563 | 0.091 | 0.014 | 0.250 | 1.000 | 0.563 (heuristic_teacher) | 0.465 | semantic |
| 马克思主义基本原理（2019春） | 0.635 | 0.560 | 0.615 | 0.013 | 0.250 | 1.000 | 0.608 (heuristic_teacher) | 0.430 | semantic |
| 决胜移动互联网：创业者的商业模式课（2019春） | 0.652 | 0.528 | 0.250 | 0.011 | 0.250 | 1.000 | 0.569 (heuristic_teacher) | 0.354 | semantic |
| 数字集成电路分析与设计（2019春） | 0.619 | 0.496 | 0.200 | 0.001 | 0.125 | 1.000 | 0.529 (heuristic_teacher) | 0.231 | semantic |
| 企业战略管理（2019春） | 0.604 | 0.485 | 0.429 | 0.003 | 0.125 | 1.000 | 0.543 (heuristic_teacher) | 0.225 | semantic |
| 创业启程（2019春） | 0.618 | 0.488 | 0.750 | 0.019 | 0.125 | 1.000 | 0.581 (heuristic_teacher) | 0.216 | semantic |
| MEMS与微系统（2019春） | 0.622 | 0.496 | 0.000 | 0.001 | 0.000 | 1.000 | 0.498 (heuristic_teacher) | 0.201 | semantic |
| 创新材料学（2019春） | 0.590 | 0.504 | 0.500 | 0.002 | 0.000 | 1.000 | 0.537 (heuristic_teacher) | 0.197 | semantic |
| e时代的教与学——慕课引发的混合式教学（2019春） | 0.650 | 0.455 | 0.000 | 0.002 | 0.250 | 1.000 | 0.521 (heuristic_teacher) | 0.187 | semantic |
| 创业101：你的客户是谁？（2019春） | 0.636 | 0.504 | 0.750 | 0.005 | 0.000 | 1.000 | 0.581 (heuristic_teacher) | 0.167 | semantic |
| 《统万城》导读(2019春) | 0.594 | 0.469 | 0.500 | 0.001 | 0.000 | 1.000 | 0.528 (heuristic_teacher) | 0.136 | semantic |
| 水彩（2019春） | 0.591 | 0.434 | 0.500 | 0.001 | 0.000 | 1.000 | 0.517 (heuristic_teacher) | 0.096 | semantic |
| 工程职业伦理（2019春） | 0.600 | 0.426 | 0.500 | 0.001 | 0.000 | 1.000 | 0.518 (heuristic_teacher) | 0.092 | semantic |
| 公共危机管理（2019春） | 0.625 | 0.424 | 0.429 | 0.005 | 0.000 | 1.000 | 0.520 (heuristic_teacher) | 0.076 | semantic |

## 6. 最终 Top-K 推荐
| rank | course | final_score |
|---:|---|---:|
| 1 | 毛泽东思想和中国特色社会主义理论体系概论（2019春） | 0.589 |
| 2 | Web前端攻城狮（2019春） | 0.465 |
| 3 | 马克思主义基本原理（2019春） | 0.430 |
| 4 | 决胜移动互联网：创业者的商业模式课（2019春） | 0.354 |
| 5 | 数字集成电路分析与设计（2019春） | 0.231 |

## 7. 推荐解释
- 课程 `毛泽东思想和中国特色社会主义理论体系概论（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.625，graph_score=0.571，prereq_score=0.000，tag_overlap=0.250，difficulty_match=1。
- 课程 `Web前端攻城狮（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.650，graph_score=0.563，prereq_score=0.091，tag_overlap=0.250，difficulty_match=1。
- 课程 `马克思主义基本原理（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.635，graph_score=0.560，prereq_score=0.615，tag_overlap=0.250，difficulty_match=1。
- 课程 `决胜移动互联网：创业者的商业模式课（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.652，graph_score=0.528，prereq_score=0.250，tag_overlap=0.250，difficulty_match=1。
- 课程 `数字集成电路分析与设计（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.619，graph_score=0.496，prereq_score=0.200，tag_overlap=0.125，difficulty_match=1。

## 8. 简短分析
该案例展示了语义召回、图召回和热门补齐进入同一候选池后，由 MLP reranker 基于真实特征完成排序；解释仅引用已记录的排序证据。
