# Case Study: U_10017973

## 1. 学生基本信息
- group: `warm`
- profile_source: `processed_profile`
- history_courses: `6`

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
| 毛泽东思想和中国特色社会主义理论体系概论（2019春） | 0.611 | 0.660 | 1.000 | 0.096 | 0.000 | 0.650 | 0.607 (heuristic_teacher) | 0.474 | semantic |
| Web前端攻城狮（2019春） | 0.640 | 0.620 | 0.273 | 0.014 | 0.000 | 0.650 | 0.534 (heuristic_teacher) | 0.291 | semantic |
| 马克思主义基本原理（2019春） | 0.611 | 0.557 | 0.538 | 0.013 | 0.125 | 0.650 | 0.543 (heuristic_teacher) | 0.239 | semantic |
| 数字集成电路分析与设计（2019春） | 0.643 | 0.498 | 1.000 | 0.001 | 0.375 | 0.650 | 0.609 (heuristic_teacher) | 0.185 | semantic |
| 决胜移动互联网：创业者的商业模式课（2019春） | 0.610 | 0.529 | 0.167 | 0.011 | 0.000 | 0.650 | 0.484 (heuristic_teacher) | 0.143 | semantic |
| 创业101：你的客户是谁？（2019春） | 0.596 | 0.512 | 0.500 | 0.005 | 0.000 | 0.650 | 0.507 (heuristic_teacher) | 0.109 | semantic |
| 创新材料学（2019春） | 0.588 | 0.503 | 0.500 | 0.002 | 0.000 | 0.650 | 0.501 (heuristic_teacher) | 0.103 | semantic |
| 企业战略管理（2019春） | 0.562 | 0.486 | 0.429 | 0.003 | 0.000 | 0.650 | 0.478 (heuristic_teacher) | 0.100 | semantic |
| 创业启程（2019春） | 0.561 | 0.462 | 0.250 | 0.019 | 0.000 | 0.650 | 0.453 (heuristic_teacher) | 0.084 | semantic |
| MEMS与微系统（2019春） | 0.634 | 0.500 | 1.000 | 0.001 | 0.000 | 0.650 | 0.569 (heuristic_teacher) | 0.079 | semantic |
| 《统万城》导读(2019春) | 0.552 | 0.459 | 0.500 | 0.001 | 0.000 | 0.650 | 0.473 (heuristic_teacher) | 0.077 | semantic |
| e时代的教与学——慕课引发的混合式教学（2019春） | 0.617 | 0.440 | 0.571 | 0.002 | 0.000 | 0.650 | 0.501 (heuristic_teacher) | 0.047 | semantic |
| 工程职业伦理（2019春） | 0.557 | 0.408 | 0.250 | 0.001 | 0.000 | 0.650 | 0.435 (heuristic_teacher) | 0.045 | semantic |
| 公共危机管理（2019春） | 0.570 | 0.399 | 0.429 | 0.005 | 0.000 | 0.650 | 0.455 (heuristic_teacher) | 0.040 | semantic |
| 水彩（2019春） | 0.594 | 0.411 | 0.500 | 0.001 | 0.000 | 0.650 | 0.476 (heuristic_teacher) | 0.039 | semantic |

## 6. 最终 Top-K 推荐
| rank | course | final_score |
|---:|---|---:|
| 1 | 毛泽东思想和中国特色社会主义理论体系概论（2019春） | 0.474 |
| 2 | Web前端攻城狮（2019春） | 0.291 |
| 3 | 马克思主义基本原理（2019春） | 0.239 |
| 4 | 数字集成电路分析与设计（2019春） | 0.185 |
| 5 | 决胜移动互联网：创业者的商业模式课（2019春） | 0.143 |

## 7. 推荐解释
- 课程 `毛泽东思想和中国特色社会主义理论体系概论（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.611，graph_score=0.660，prereq_score=1.000，difficulty_match=1。
- 课程 `Web前端攻城狮（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.640，graph_score=0.620，prereq_score=0.273，difficulty_match=1。
- 课程 `马克思主义基本原理（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.611，graph_score=0.557，prereq_score=0.538，tag_overlap=0.125，difficulty_match=1。
- 课程 `数字集成电路分析与设计（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.643，graph_score=0.498，prereq_score=1.000，tag_overlap=0.375，difficulty_match=1。
- 课程 `决胜移动互联网：创业者的商业模式课（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.610，graph_score=0.529，prereq_score=0.167，difficulty_match=1。

## 8. 简短分析
该案例展示了语义召回、图召回和热门补齐进入同一候选池后，由 MLP reranker 基于真实特征完成排序；解释仅引用已记录的排序证据。
