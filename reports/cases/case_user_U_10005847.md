# Case Study: U_10005847

## 1. 学生基本信息
- group: `cold_zero_or_one`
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
| 水彩（2019春） | 0.606 | 0.521 | 0.000 | 0.001 | 0.000 | 1.000 | 0.499 (heuristic_teacher) | 0.272 | semantic |
| MEMS与微系统（2019春） | 0.579 | 0.502 | 0.000 | 0.001 | 0.000 | 1.000 | 0.482 (heuristic_teacher) | 0.261 | semantic |
| 创业101：你的客户是谁？（2019春） | 0.625 | 0.502 | 0.250 | 0.005 | 0.125 | 1.000 | 0.538 (heuristic_teacher) | 0.243 | semantic |
| 公共危机管理（2019春） | 0.644 | 0.521 | 0.000 | 0.005 | 0.000 | 1.000 | 0.514 (heuristic_teacher) | 0.229 | semantic |
| 创业启程（2019春） | 0.651 | 0.512 | 0.000 | 0.019 | 0.000 | 1.000 | 0.514 (heuristic_teacher) | 0.192 | semantic |
| 《统万城》导读(2019春) | 0.622 | 0.513 | 0.500 | 0.001 | 0.000 | 1.000 | 0.553 (heuristic_teacher) | 0.183 | semantic |
| 企业战略管理（2019春） | 0.644 | 0.498 | 0.000 | 0.003 | 0.000 | 1.000 | 0.507 (heuristic_teacher) | 0.166 | semantic |
| 创新材料学（2019春） | 0.617 | 0.495 | 0.500 | 0.002 | 0.000 | 1.000 | 0.545 (heuristic_teacher) | 0.158 | semantic |
| 数字集成电路分析与设计（2019春） | 0.549 | 0.499 | 0.000 | 0.001 | 0.000 | 0.650 | 0.435 (heuristic_teacher) | 0.145 | semantic |
| 工程职业伦理（2019春） | 0.641 | 0.520 | 0.250 | 0.001 | 0.125 | 0.650 | 0.515 (heuristic_teacher) | 0.143 | semantic |
| e时代的教与学——慕课引发的混合式教学（2019春） | 0.618 | 0.523 | 0.000 | 0.002 | 0.000 | 0.650 | 0.469 (heuristic_teacher) | 0.127 | semantic |
| 马克思主义基本原理（2019春） | 0.640 | 0.501 | 0.154 | 0.013 | 0.125 | 0.650 | 0.499 (heuristic_teacher) | 0.112 | semantic |
| 决胜移动互联网：创业者的商业模式课（2019春） | 0.622 | 0.489 | 0.000 | 0.011 | 0.000 | 0.650 | 0.460 (heuristic_teacher) | 0.090 | semantic |
| 毛泽东思想和中国特色社会主义理论体系概论（2019春） | 0.641 | 0.448 | 0.000 | 0.096 | 0.125 | 0.650 | 5.000 (remote_llm_teacher) | 0.087 | semantic |
| Web前端攻城狮（2019春） | 0.597 | 0.452 | 0.000 | 0.014 | 0.000 | 0.650 | 0.439 (heuristic_teacher) | 0.070 | semantic |

## 6. 最终 Top-K 推荐
| rank | course | final_score |
|---:|---|---:|
| 1 | 水彩（2019春） | 0.272 |
| 2 | MEMS与微系统（2019春） | 0.261 |
| 3 | 创业101：你的客户是谁？（2019春） | 0.243 |
| 4 | 公共危机管理（2019春） | 0.229 |
| 5 | 创业启程（2019春） | 0.192 |

## 7. 推荐解释
- 课程 `水彩（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.606，graph_score=0.521，prereq_score=0.000，difficulty_match=1。
- 课程 `MEMS与微系统（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.579，graph_score=0.502，prereq_score=0.000，difficulty_match=1。
- 课程 `创业101：你的客户是谁？（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.625，graph_score=0.502，prereq_score=0.250，tag_overlap=0.125，difficulty_match=1。
- 课程 `公共危机管理（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.644，graph_score=0.521，prereq_score=0.000，difficulty_match=1。
- 课程 `创业启程（2019春）` 来自 semantic 召回；排序依据为 semantic_score=0.651，graph_score=0.512，prereq_score=0.000，difficulty_match=1。

## 8. 简短分析
该案例展示了语义召回、图召回和热门补齐进入同一候选池后，由 MLP reranker 基于真实特征完成排序；解释仅引用已记录的排序证据。
