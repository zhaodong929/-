# Case Study: U_10016927

## 1. 学生基本信息
- group: `observed`
- profile_source: `processed_profile`
- history_courses: `1`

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
| MEMS与微系统（2019春） | 0.566 | 0.492 | 0.000 | 0.001 | 0.000 | 1.000 | 0.474 (heuristic_teacher) | 0.255 | semantic |
| 创业101：你的客户是谁？（2019春） | 0.622 | 0.509 | 0.000 | 0.005 | 0.000 | 1.000 | 0.502 (heuristic_teacher) | 0.208 | semantic |
| 马克思主义基本原理（2019春） | 0.620 | 0.546 | 0.077 | 0.013 | 0.125 | 0.650 | 0.497 (heuristic_teacher) | 0.200 | semantic |
| Web前端攻城狮（2019春） | 0.585 | 0.544 | 0.000 | 0.014 | 0.000 | 0.650 | 0.462 (heuristic_teacher) | 0.193 | semantic |
| 毛泽东思想和中国特色社会主义理论体系概论（2019春） | 0.608 | 0.533 | 0.000 | 0.096 | 0.000 | 0.650 | 0.468 (heuristic_teacher) | 0.192 | semantic |
| 创新材料学（2019春） | 0.586 | 0.499 | 0.500 | 0.002 | 0.000 | 1.000 | 0.534 (heuristic_teacher) | 0.191 | semantic |
| 创业启程（2019春） | 0.619 | 0.491 | 0.000 | 0.019 | 0.000 | 1.000 | 0.495 (heuristic_teacher) | 0.185 | semantic |
| 企业战略管理（2019春） | 0.599 | 0.483 | 0.000 | 0.003 | 0.000 | 1.000 | 0.485 (heuristic_teacher) | 0.180 | semantic |
| 水彩（2019春） | 0.569 | 0.449 | 0.000 | 0.001 | 0.000 | 1.000 | 0.462 (heuristic_teacher) | 0.169 | semantic |
| 数字集成电路分析与设计（2019春） | 0.535 | 0.496 | 0.000 | 0.001 | 0.000 | 0.650 | 0.428 (heuristic_teacher) | 0.152 | semantic |
| 《统万城》导读(2019春) | 0.604 | 0.482 | 0.500 | 0.001 | 0.000 | 1.000 | 0.536 (heuristic_teacher) | 0.147 | semantic |
| 决胜移动互联网：创业者的商业模式课（2019春） | 0.605 | 0.524 | 0.000 | 0.011 | 0.000 | 0.650 | 0.464 (heuristic_teacher) | 0.142 | semantic |
| 公共危机管理（2019春） | 0.623 | 0.449 | 0.000 | 0.005 | 0.000 | 1.000 | 0.484 (heuristic_teacher) | 0.128 | semantic |
| 工程职业伦理（2019春） | 0.597 | 0.436 | 0.250 | 0.001 | 0.125 | 0.650 | 0.472 (heuristic_teacher) | 0.075 | semantic |
| e时代的教与学——慕课引发的混合式教学（2019春） | 0.618 | 0.465 | 0.000 | 0.002 | 0.000 | 0.650 | 0.452 (heuristic_teacher) | 0.069 | semantic |

## 6. 最终 Top-K 推荐
| rank | course | final_score |
|---:|---|---:|
| 1 | MEMS与微系统（2019春） | 0.255 |
| 2 | 创业101：你的客户是谁？（2019春） | 0.208 |
| 3 | 马克思主义基本原理（2019春） | 0.200 |
| 4 | Web前端攻城狮（2019春） | 0.193 |
| 5 | 毛泽东思想和中国特色社会主义理论体系概论（2019春） | 0.192 |

## 7. 推荐解释
- 课程 `MEMS与微系统（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.566，graph_score=0.492，prereq_score=0.000，difficulty_match=1。
- 课程 `创业101：你的客户是谁？（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.622，graph_score=0.509，prereq_score=0.000，difficulty_match=1。
- 课程 `马克思主义基本原理（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.620，graph_score=0.546，prereq_score=0.077，tag_overlap=0.125，difficulty_match=1。
- 课程 `Web前端攻城狮（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.585，graph_score=0.544，prereq_score=0.000，difficulty_match=1。
- 课程 `毛泽东思想和中国特色社会主义理论体系概论（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.608，graph_score=0.533，prereq_score=0.000，difficulty_match=1。

## 8. 简短分析
该案例展示了语义召回、图召回和热门补齐进入同一候选池后，由 MLP reranker 基于真实特征完成排序；解释仅引用已记录的排序证据。
