# MOOCCube Data Inspection Report

- Detected root: `D:\帝国理工\毕设\LLM算法推荐项目\data\MOOCCube\MOOCCube`
- File count: `48`

## Inferred Roles

- **courses**: `entities\course.json`, `MOOCQA\tuples\course.csv`, `MOOCQA\tuples\rel_school_course.csv`, `MOOCQA\tuples\rel_teacher_course.csv`, `MOOCQA\tuples\rel_user_course.csv`, `relations\school-course.json`, `relations\teacher-course.json`, `relations\user-course.json`
- **users**: `entities\user.json`, `MOOCQA\tuples\user.csv`
- **interactions**: `MOOCQA\tuples\rel_user_course.csv`, `relations\user-course.json`
- **concepts**: `entities\concept.json`, `MOOCQA\tuples\concept.csv`, `MOOCQA\tuples\rel_course_concept.csv`, `MOOCQA\tuples\rel_field_concept.csv`, `MOOCQA\tuples\rel_video_concept.csv`, `relations\course-concept.json`, `relations\video-concept.json`
- **course_concepts**: `MOOCQA\tuples\rel_course_concept.csv`, `relations\course-concept.json`
- **course_videos**: `MOOCQA\tuples\rel_course_video.csv`, `relations\course-video.json`
- **video_concepts**: `MOOCQA\tuples\rel_video_concept.csv`, `relations\video-concept.json`
- **teachers**: `entities\teacher.json`, `MOOCQA\tuples\rel_school_teacher.csv`, `MOOCQA\tuples\rel_teacher_course.csv`, `MOOCQA\tuples\teacher.csv`, `relations\school-teacher.json`, `relations\teacher-course.json`
- **schools**: `entities\school.json`, `MOOCQA\tuples\rel_school_course.csv`, `MOOCQA\tuples\rel_school_teacher.csv`, `MOOCQA\tuples\school.csv`, `relations\school-course.json`, `relations\school-teacher.json`
- **prerequisites**: `additional_information\prerequisite_prediction.json`, `MOOCQA\tuples\rel_prerequisite_dependency.csv`, `relations\prerequisite-dependency.json`

## File Tree

- `additional_information\concept_infomation.json` - 472,596,999 bytes - `.json`
- `additional_information\prerequisite_prediction.json` - 54,153,826 bytes - `.json`
- `additional_information\user_video_act.json` - 1,754,259,311 bytes - `.json`
- `entities\concept.json` - 33,628,404 bytes - `.json`
- `entities\course.json` - 4,658,212 bytes - `.json`
- `entities\paper.json` - 780,580,584 bytes - `.json`
- `entities\school.json` - 121,592 bytes - `.json`
- `entities\teacher.json` - 1,019,033 bytes - `.json`
- `entities\user.json` - 57,348,126 bytes - `.json`
- `entities\video.json` - 337,119,820 bytes - `.json`
- `MOOCQA\1_hop\1hop.txt` - 6,642,391 bytes - `.txt`
- `MOOCQA\1_hop\1hop_A.txt` - 1,560,663 bytes - `.txt`
- `MOOCQA\1_hop\1hop_B.txt` - 3,075,075 bytes - `.txt`
- `MOOCQA\1_hop\1hop_C.txt` - 2,006,653 bytes - `.txt`
- `MOOCQA\multi_hop\multihop.txt` - 15,332,702 bytes - `.txt`
- `MOOCQA\multi_hop\multihop_A.txt` - 10,725,576 bytes - `.txt`
- `MOOCQA\multi_hop\multihop_B.txt` - 3,096,632 bytes - `.txt`
- `MOOCQA\multi_hop\multihop_C.txt` - 1,510,494 bytes - `.txt`
- `MOOCQA\tuples\concept.csv` - 29,814 bytes - `.csv`
- `MOOCQA\tuples\course.csv` - 43,266 bytes - `.csv`
- `MOOCQA\tuples\paper.csv` - 541,775 bytes - `.csv`
- `MOOCQA\tuples\rel_concept_paper.csv` - 345,950 bytes - `.csv`
- `MOOCQA\tuples\rel_course_concept.csv` - 651,878 bytes - `.csv`
- `MOOCQA\tuples\rel_course_video.csv` - 114,678 bytes - `.csv`
- `MOOCQA\tuples\rel_field_concept.csv` - 1,962 bytes - `.csv`
- `MOOCQA\tuples\rel_prerequisite_dependency.csv` - 14,604 bytes - `.csv`
- `MOOCQA\tuples\rel_school_course.csv` - 32,338 bytes - `.csv`
- `MOOCQA\tuples\rel_school_teacher.csv` - 42,449 bytes - `.csv`
- `MOOCQA\tuples\rel_teacher_course.csv` - 113,090 bytes - `.csv`
- `MOOCQA\tuples\rel_user_course.csv` - 1,169,244 bytes - `.csv`
- `MOOCQA\tuples\rel_user_video.csv` - 10,232,251 bytes - `.csv`
- `MOOCQA\tuples\rel_video_concept.csv` - 257,510 bytes - `.csv`
- `MOOCQA\tuples\school.csv` - 5,439 bytes - `.csv`
- `MOOCQA\tuples\teacher.csv` - 37,389 bytes - `.csv`
- `MOOCQA\tuples\user.csv` - 96,829 bytes - `.csv`
- `MOOCQA\tuples\video.csv` - 97,065 bytes - `.csv`
- `relations\concept-field.json` - 6,667,979 bytes - `.json`
- `relations\concept-paper.json` - 57,041,646 bytes - `.json`
- `relations\course-concept.json` - 10,366,598 bytes - `.json`
- `relations\course-video.json` - 3,322,536 bytes - `.json`
- `relations\parent-son.json` - 7,341,554 bytes - `.json`
- `relations\prerequisite-dependency.json` - 55,538 bytes - `.json`
- `relations\school-course.json` - 31,697 bytes - `.json`
- `relations\school-teacher.json` - 42,134 bytes - `.json`
- `relations\teacher-course.json` - 110,741 bytes - `.json`
- `relations\user-course.json` - 31,347,978 bytes - `.json`
- `relations\user-video.json` - 400,650,262 bytes - `.json`
- `relations\video-concept.json` - 19,246,462 bytes - `.json`

## Bounded Samples

### `additional_information\concept_infomation.json`

```text
{"name": "《三国史记》", "baidu_snippet_zh": [{"title": "《三国史记》是什么时代作品?_百度知道", "url": "http://www.baidu.com/link?url=BHZczcq675OSYTcmVaHRbU0w5-emSW8DsTqgS2cqnSJTp0jOcjF6FyekRs4ttVydoKWv0nA4ojvV5Dj-nqOrb_", "snippet": "最佳答案: 　　《三国史记》(韩语发音:Samguk sagi)是一部记述朝鲜半岛三国新罗、百济、高句丽的正史。1145年(高丽仁宗二十三年)金富轼等以汉文编撰,采纪传体。共...更多关于《三国史记》的问题>>", "score": 1.0}, {"title": "《三国史记》(金富轼)【摘要 书评 试读】- 京东图书", "url": "http://www.baidu.com/link?url=43FdcV
{"name": "世界历史", "wiki_abstract": "'''世界历史'''，简称'''世界史'''，又称'''人类史'''，一般是指有[[人类]]以来[[地球]]上历史的总和，虽然[[世界]]历史本身早在人类[[文明]]出现之前就存在，但人类一直到近现代才真正用这个概念来研究和述说历史。世界历史根据不同的时间段，可以分为[[古代史]]、[[近代史]]、现代史等；根据不同的地区，可分为不同地区的历史，例如[[中国历史]]、[[美国历史]]；根据不同的代表事物，可以分为不同事物的历史，例如[[环境史]]、[[航空史]]。\n<<人类>>'''人类'''（），是个有别于生物学“[[人]]”的概念的社会学、文化学用语，从名称中的“类”字就能看出它是个集合概念，包含[[个人]]、各[[民族]]或[[族群]]，还可以延伸到人类[[文明]]或社会的范畴，有时候也可以指[[世界]]全体[[人口]]的总和《汉语大词典》p.1056
{"name": "古代中世纪", "baidu_snippet_zh": [{"title": "世界古代中世纪史_百度百科", "url": "http://www.baidu.com/link?url=BmQlA5UOYKe4mnGhEWMs1TuUVT0OXJiMI95PJaHnRfXVfpHIb4qhOEgBsRa-OP17U8yckp-if2cwpNnAIjc9loevsES1HhylmYTqj84yYJteFtW9GjfSgHtAtKI53M0peBrqq8bD-Mv7YcIY6C8pzkkkHU34cxqaB3zn3PE9d_FmnRsJutAPtHP0Xv7p0yBf", "snippet": "本书侧重于文明史的视角，以活泼生动的形式叙述了世界古代诸文明及欧洲中世文明的兴衰历程，并揭示其主要特征。作者在充分占有原始文献并吸收海内外最新研究成果的基础上，结合自己的执教和研究心得，对世界古代中世纪史进行了系统而简
```

### `additional_information\prerequisite_prediction.json`

```text
{"c1": "B树", "c2": "IP地址", "label": -1, "predict": [0.9997708380222321, 0.0002291518361744238]}
{"c1": "B树", "c2": "KMP算法", "label": -1, "predict": [0.8503086388111114, 0.14969135709106923]}
{"c1": "B树", "c2": "ML语言", "label": -1, "predict": [0.9556086957454681, 0.04439132527331822]}
```

### `additional_information\user_video_act.json`

```text
{"id": "U_8126464", "activity": [{"course_id": "C_course-v1:TsinghuaX+00740123_X+sp", "video_id": "V_00990e1b22984f2f98f403475efb5548", "watching_count": 3, "video_duration": 351.0, "local_watching_time": 107, "video_progress_time": 133.09999704360962, "video_start_time": 0.0, "video_end_time": 351.0, "local_start_time": "2019-02-10 09:11:48", "local_end_time": "2019-02-10 09:13:35"}, {"course_id": "C_course-v1:Tsing
{"id": "U_8650752", "activity": [{"course_id": "C_course-v1:TsinghuaX+00740043X_2015_T2+sp", "video_id": "V_00a75596b54a48778482dc8cd002d3c4", "watching_count": 12, "video_duration": 419.0, "local_watching_time": 386, "video_progress_time": 475.3400101661682, "video_start_time": 0.0, "video_end_time": 419.0, "local_start_time": "2018-03-14 19:45:45", "local_end_time": "2018-03-14 20:00:36"}, {"course_id": "C_course-v
{"id": "U_131074", "activity": [{"course_id": "C_course-v1:TsinghuaX+30240184_2X+sp", "video_id": "V_013d6c4391f14bb5b45bd5a4d2cfb344", "watching_count": 1, "video_duration": 332.0, "local_watching_time": 43, "video_progress_time": 8.329999923706055, "video_start_time": 0.0, "video_end_time": 8.329999923706055, "local_start_time": "2018-11-15 20:34:22", "local_end_time": "2018-11-15 20:35:05"}, {"course_id": "C_cours
```

### `entities\concept.json`

```text
{"id": "K_《三国史记》_世界历史", "name": "《三国史记》", "en": "History of Three States in Ancient Korea", "explanation": "学科：世界历史_古代中世纪_东北亚 定义：朝鲜现存的最古史书，1145年高丽王朝的学者金富轼(1075-1151)用古汉语撰成，记述了新罗、高句丽和百济三国的史事。 见载：《世界历史名词》第一版"}
{"id": "K_T_世界历史_世界历史", "name": "世界历史"}
{"id": "K_T_古代中世纪_世界历史", "name": "古代中世纪"}
```

### `entities\course.json`

```text
{"id": "C_course-v1:McGillX+ATOC185x+2015_T1", "name": "自然灾害（自主模式）", "prerequisites": "无", "about": "<p>地球上没有一处地方不发生自然灾害。当我们以科学的眼光看待这些自然灾害的原因和本质时，我们可以更好地减轻灾难的后果。然而，随着世界人口持续增长，越来越多的人受到灾害的威胁。本门课程将探索不同类型自然灾害背后的科学原理，以及人类在控制、预测这些灾害方面的可为与不可为。学完课程后，学生可以深入理解自然灾害，而不仅仅是停留在新闻标题的了解。同时，还将学到减小自然灾害影响的方式。</p><p>每一个人都应该理解自然灾害发生的科学原理。城市规划者需要知道房屋建造的合适位置。政治家需要做出科学合理的决策。紧急管理官员需要知道潜在灾难的本质，以及预防灾难的方式。记者则需要科学准确地进行报导。</p><p>你将学到：</p><p>● 探讨人类
{"id": "C_course-v1:TsinghuaX+THESIS2015X+2015_T1", "name": "2015年清华大学研究生学位论文答辩（二）", "prerequisites": "无先修要求", "about": "<p>学位论文答辩环节是研究生培养的重要环节，为了充分发挥该环节的育人作用，搭建学术交流的平台，进一步保障和提高研究生培养质量，清华大学研究生院从2014年开始，从申请学位的博士、硕士研究生中选取了部分具有代表性的学位论文答辩进行录像，并首次将答辩视频上传学堂在线，获得了社会各界的认可和积极反响。</p><p>2015年，清华大学将继续这一形式，遴选不同专业的博士、硕士研究生的学位论文答辩视频，继续以MOOC形式共享呈现给大家，以使更多的人能够分享这些资源，搭建更为广阔的学术交流平台。</p><p>如果这些视频能对您的学术研究有所帮助和启发，则是我们十分期待并愿意看到的事。</p>", "c
{"id": "C_course-v1:TsinghuaX+THESIS2014_1X_tv+_2014_", "name": "2014年清华大学研究生学位论文答辩（一）", "prerequisites": "无先修要求", "about": "<p>学位论文答辩环节是研究生培养的重要环节，为了充分发挥该环节的育人作用，搭建学术交流的平台，进一步保障和提高研究生培养质量，清华大学研究生院从2014年春季学期申请学位的博士、硕士研究生中选取了部分具有代表性的学位论文答辩进行录像，并首次将答辩视频上传学堂在线，以使更多的人能够分享这些资源，搭建更为广阔的学术交流平台。\r\n本学期将会有来自经管学院、五道口金融学院、化学系、马克思主义学院、建筑学院、人文学院、交叉信息研究院、航天航空学院、计算机系、工程物理系、自动化系、物理系、新闻学院等不同院系的二十余名博士、硕士研究生的学位论文答辩视频，涵盖十余个学科。\r\n如果这些视频能
```

### `entities\paper.json`

```text
{"id": "P_53e9a3c7b7602d9702cd6212", "name": "", "abstract": "", "authors": [{"id": "53f42758dabfaeb22f3ca5f6", "name": "Sf Altschul"}, {"id": "53f431fbdabfaec09f14e89e", "name": "Tl Madden"}, {"id": "53f4d495dabfaef34bf809be", "name": "Aa Schaffer"}, {"id": "53f66247dabfaebd90189718", "name": "J Zhang"}, {"id": "5604f90345cedb339650b96e", "name": "Z Zhang"}, {"id": "5448c256dabfae87b7e74d80", "name": "W Miller"}, {"
{"id": "P_53e9b394b7602d9703e763a6", "name": "", "abstract": "The BLAST programs are widely used tools for searching protein and DNA databases for sequence similarities. For protein comparisons, a variety of definitional, algorithmic and statistical refinements described here permits the execution time of the BLAST programs to be decreased substantially while enhancing their sensitivity to weak similarities. A new cr
{"id": "P_53e9b394b7602d9703e763a7", "name": "", "abstract": "", "authors": [{"id": "53f45132dabfaee43eca87e2", "name": "Sf. Altshul"}], "doi": "", "lang": "en", "num_citation": 54551, "sourcetype": "publication", "title": "Gapped-BLAST and PSI-BLAST: a new generation of protein database search programs", "venue": {"info": {"name": "Nucleic Acids Research"}, "issue": "", "volume": ""}, "year": 1991}
```

### `entities\school.json`

```text
{"id": "S_BNU", "name": "北京师范大学", "about": "北京师范大学（Beijing Normal University）简称“北师大”，由中华人民共和国教育部直属，中央直管副部级建制，位列“211工程”、“985工程”，入选国家“珠峰计划”、“2011计划”、“111计划”、“卓越法律人才教育培养计划”，设有研究生院，是一所以教师教育、教育科学和文理基础学科为主要特色的综合性全国重点大学。"}
{"id": "S_UQx", "name": "昆士兰大学", "about": "昆士兰大学（The University of Queensland），简称昆大，世界50强名校 、澳大利亚顶尖学府、著名高等科研学府之一。澳大利亚常春藤名校联盟“八大名校”之一"}
{"id": "S_UESTC", "name": "电子科技大学", "about": "电子科技大学（University of Electronic Science and Technology of China）坐落于四川省会成都市，直属中华人民共和国教育部，由教育部、工业和信息化部、四川省和成都市共建。位列“世界一流大学和一流学科”、“985工程”、“211工程”，入选2011计划、111计划、卓越工程师教育培养计划、国家建设高水平大学公派研究生项目、中国政府奖学金来华留学生接收院校、全国深化创新创业教育改革示范高校，两电一邮成员。是一所完整覆盖整个电子类学科，以电子信息科学技术为核心，以工为主，理工渗透，理、工、管、文、医协调发展的多科性研究型全国重点大学，被誉为“中国电子类院校的排头兵”。"}
```

### `entities\teacher.json`

```text
{"id": "T_方维奇", "name": "方维奇", "about": "方维奇，男，陕西工业职业技术学院教师，讲师。主持并参与院级科研项目3项，发表教科研论文13篇，主编教材2本。多次获得全国高职高专教师教学能力大赛一等奖，并指导学生获得技能竞赛一等奖。"}
{"id": "T_范茂魁", "name": "范茂魁", "about": "范茂魁（1979-）男，教授，硕士学位，教龄17年，主要从事《消防燃烧学》、《化学基础》、《危险化学品安全管理基础》等课程的教学与研究。"}
{"id": "T_连小珉", "name": "连小珉", "about": "连小珉，男，1955年生于重庆。清华大学教授，清华大学机械工程学位分委会副主席。中国汽车工程学会汽车电子技术分会和汽车智能交通分会副主任、振动工程学报编委。\n历任清华大学校学术委员会委员、清华大学汽车工程系学术委员会主任。在清华大学取得学士、硕士和博士学位。在日本五十铃汽车公司做过汽车设计研修，在美国加州伯克利大学做过智能交通系统访问学者。\n主要研究：噪声振动控制、汽车电子控制、车辆动态测控。著有《动态信号内积分析原理》一书，在清华大学主讲研究生学位课程“动态测试与分析”。获得过北京市优秀教师、中国汽车工业优秀人才等称号。获得过国家发明奖（二等奖1）。发表过研究论文百余篇，获得过国家授权发明专利十余项。"}
```

### `entities\user.json`

```text
{"id": "U_7001215", "name": "李喜锋", "course_order": ["C_course-v1:TsinghuaX+00740043_2x_2015_T2+sp", "C_course-v1:TsinghuaX+30240184+sp", "C_course-v1:TsinghuaX+00740043X_2015_T2+sp", "C_course-v1:TsinghuaX+10421094X_2015_2+sp", "C_course-v1:TsinghuaX+30240184_2X+sp"], "enroll_time": ["2017-05-01 11:07:53", "2017-05-17 10:07:17", "2017-05-01 11:09:21", "2017-11-30 14:14:40", "2017-08-18 21:21:32"]}
{"id": "U_10402446", "name": "五元香", "course_order": ["C_course-v1:TsinghuaX+00510888X+2019_T1", "C_course-v1:TsinghuaX+30640014X+sp"], "enroll_time": ["2019-06-14 08:50:04", "2019-01-04 20:36:07"]}
{"id": "U_10359065", "name": "魏珊", "course_order": ["C_course-v1:TsinghuaX+00612642X+sp", "C_course-v1:TsinghuaX+80000271X+sp"], "enroll_time": ["2019-01-18 21:19:56", "2019-01-14 21:54:54"]}
```

### `entities\video.json`

```text
{"id": "V_c20d824ce5f440b4bfc7ac7c4146735a", "name": "4-1协商解除劳动合同的操作", "start": [39460, 43010, 45060, 48690, 50780, 53170, 55460, 61780, 64720, 69940, 74220, 76980, 88340, 89460, 92500, 98880, 103730, 106770, 111860, 114170, 118330, 120700, 124050, 126560, 132890, 134410, 136370, 139800, 141860, 144490, 148080, 152320, 154010, 156900, 159920, 160780, 164770, 170330, 173490, 176650, 178600, 183220, 187780, 191140, 195
{"id": "V_d290e25363644cb8aae46890b7f3382f", "name": "任务1唐诗赏析软件设计", "start": [705, 2983, 5460, 9002, 14622, 16571, 20474, 23856, 28072, 30857, 33972, 38383, 44604, 48258, 51620, 54148, 59500, 64359, 70872, 75436, 85691, 93007, 103949, 109033, 118033, 122373, 128083, 137112, 146569, 151092, 155104, 157696, 161917, 164602, 169986, 172308, 180874, 194120, 201309, 208604, 225618, 232391, 239995, 243719, 247649, 249492, 2
{"id": "V_8d10a4e2dfb348c986323147a381f870", "name": "11-3 课件视频与讲义", "start": [19087, 19699, 28003, 30770, 34652, 37064, 42252, 43699, 45720, 48103, 51188, 53821, 57256, 58322, 61308, 63982, 67473, 70860, 72912, 76879, 81353, 84953, 88320, 90116, 91973, 93305, 96052, 98713, 102501, 105454, 110261, 112727, 115576, 117678, 121073, 124461, 127231, 129199, 133114, 136436, 142115, 144861, 149271, 152363, 155166, 158221, 1
```

### `MOOCQA\1_hop\1hop.txt`

```text
王大亮是否开了病理学这门课？	[T_王大亮]是否开了[C_course-v1:TsinghuaX+20190222+2019_T1]这门课？	老师_课程	是	None	B
标准元是哪些课程的重要概念？	[K_标准元_数学]是哪些课程的重要概念？	概念_课程	计算机科学和Python编程导论	C_course-v1:MITx+6_00_1x+sp	A
乔凤娟是不是看过操作系统第21章第2节？	[U_6631970]是不是看过[V_c1cffea66a8e4e0a94995a0ccf367814]？	用户_视频	否	None	B
```

### `MOOCQA\1_hop\1hop_A.txt`

```text
请问有哪些文献是关于数据组织的？	请问有哪些文献是关于[K_数据组织_计算机科学技术]的？	概念_论文	Preliminary Study on GIS Cognition and Data Organization|Data organization and management system and method|Apparatus and method for computerized multi-media data organization and transmission	P_53e9b8fcb7602d97044e3708|P_56d88933dabfae2eeea7a20f|P_56d88219dabfae2eee702322	A
数据结构第8章第31节是来源于哪门课的视频？	[V_278a177bc648459e8d4e51d89294f138是来源于哪门课的视频？	视频_课程	数据结构下	C_course-v1:TsinghuaX+30240184_2X+sp	A
数据结构第12章第4节中讲了哪些重点？	[V_ce82591e304847ab9a50c4198ed97988]中讲了哪些重点？	视频_概念	向量|数据结构|后继	K_向量_数学|K_数据结构_数学|K_后继_数学	A
```

### `MOOCQA\1_hop\1hop_B.txt`

```text
看过数据结构第3章第13节视频的同学里有唐安国么？	看过[V_d52c98802bb348399e3226231216e226]视频的同学里有[U_10466364]么？	视频_用户	否	None	B
李任伟是不是在学计算机科学和Python编程导论？	[U_1024835]是不是在学[C_course-v1:MITx+6_00_1x+sp]？	用户_课程	是	None	B
王婷媛选了操作系统这门课吗？	[U_8353367]选了[C_course-v1:TsinghuaX+30240243X+sp]这门课吗？	用户_课程	否	None	B
```

### `MOOCQA\1_hop\1hop_C.txt`

```text
有多少同学选修了工程材料？	有多少同学选修了[C_course-v1:TsinghuaX+20350033X+sp]？	课程_用户	24	None	C
有多少同学选修了微纳加工技术？	有多少同学选修了[C_course-v1:TsinghuaX+30260112X+sp]？	课程_用户	26	None	C
多少同学学习过C++语言程序设计进阶 第5章第8节？	多少同学学习过[V_21523c937acd4285ac75fb3ed90f45e0]？	视频_用户	120	U_7434271|U_6124973|U_6230904|U_4440758|U_502495|U_7544703|U_9018503|U_5860059|U_2788183|U_6649091|U_4645257|U_9565778|U_286582|U_645039|U_334287|U_6540172|U_11026215|U_7948198|U_6063593|U_445695|U_10889707|U_4440889|U_10023426|U_8168378|U_8451978|U_3209102|U_3258068|U_9813138|U_5217180|U_512818|U_10285466|U_8538291|U_7990114|U_360244|U
```

### `MOOCQA\multi_hop\multihop.txt`

```text
邓俊辉的课程中讲解分类和向量的视频有什么？	[T_邓俊辉]的课程中讲解[K_分类_计算机科学技术]和[K_向量_数学]的视频有什么？	老师_概念_视频	数据结构第8章第1节|数据结构第11章第2节	V_0c8cbdd4485541fcaf10453b989a8826|V_4bb5e3a219dc4bf0ad8e55a6c36a5493	A
邱泽琼和陆秀贞都选了数据结构上这门课对么？	[U_685182]和[U_2464581]都选了[C_course-v1:TsinghuaX+30240184+sp]这门课对么？	用户_课程_用户	是	None	B
徐明星讲的课中同时包含数据类型和输入输出的视频有多少？	[T_徐明星]讲的课中同时包含[K_数据类型_计算机科学技术]和[K_输入输出_计算机科学技术]的视频有多少？	老师_概念_视频	3	V_e9965cd7ae1943ad901b616e76702b6e|V_2a8b4c5628084e1d9e10077a0fe29516|V_1bbd70af595347b88fcf3059d9e0e38e	C
```

### `MOOCQA\multi_hop\multihop_A.txt`

```text
邓俊辉的课程中讲解分类和向量的视频有什么？	[T_邓俊辉]的课程中讲解[K_分类_计算机科学技术]和[K_向量_数学]的视频有什么？	老师_概念_视频	数据结构第8章第1节|数据结构第11章第2节	V_0c8cbdd4485541fcaf10453b989a8826|V_4bb5e3a219dc4bf0ad8e55a6c36a5493	A
讲了传递函数的数据结构上课程还讲了什么概念？	讲了[K_传递函数_数学]的[C_course-v1:TsinghuaX+30240184+sp]课程还讲了什么概念？	概念_课程_概念	连通图|数据对象|结点|连通域|溢出|几何分布|函数|完全类|ML语言|可达区域|栈顶|调和级数|上界|梯形|有根树|图灵机|迭代算法|尺规作图法|赋值|递归调用|选择排序|对合|入度|输入规模|二路归并|子集|广度优先搜索|关联矩阵|后进先出|缓存|有向图|闭区间|兄弟|工作流|二叉树|阶乘|数据结构|多项式|数据组织|重构|实轴|深度|准线|数学归纳法|数据|数据包|B树|减法|划分|曲线|分治|操作系统|循环模|叶节点|域名|邻接矩阵|概率分布|大于|数理逻辑|语义|一致性|后序遍历|类结构|树算法|逻辑表达式|先进先出|图的遍历|开区间|递归函数|运行时间|层次遍历|子串|直径|画家算法|队头|稳定性|树表示|抽象数据类型|有效性|批量|邻
高俞上过的课程的老师有谁？	[U_10800550]上过的课程的老师有谁？	用户_课程_老师	李超|郑莉|杨晶|徐明星	T_李超|T_郑莉|T_杨晶|T_徐明星	A
```

### `MOOCQA\multi_hop\multihop_B.txt`

```text
邱泽琼和陆秀贞都选了数据结构上这门课对么？	[U_685182]和[U_2464581]都选了[C_course-v1:TsinghuaX+30240184+sp]这门课对么？	用户_课程_用户	是	None	B
刘力坚的同学是不是有选过医学文献检索的？	[U_8452203]的同学是不是有选过[C_course-v1:CSU+CSU002+2019_T1]的？	用户_课程_用户_课程	是	None	B
数据结构下中的数据结构第8章第34节是不是讲述了最优性？	[C_course-v1:TsinghuaX+30240184_2X+sp]中的[V_00d8c1ba5eaa473f8cdd24781f0d93b9]是不是讲述了[K_最优性_数学]？	课程_视频_概念	否	None	B
```

### `MOOCQA\multi_hop\multihop_C.txt`

```text
链表在麻省理工学院学校开设的多少门课程中涉及了？	[K_链表_计算机科学技术]在[S_MITx]学校开设的多少门课程中涉及了？	学校_课程_概念	1	计算机科学和Python编程导论	C
王燕老师有多少个学生？	[T_王燕]老师有多少个学生？	老师_课程_用户	2	U_7007487|U_2232785	C
徐明星讲的课中同时包含数据类型和输入输出的视频有多少？	[T_徐明星]讲的课中同时包含[K_数据类型_计算机科学技术]和[K_输入输出_计算机科学技术]的视频有多少？	老师_概念_视频	3	V_e9965cd7ae1943ad901b616e76702b6e|V_2a8b4c5628084e1d9e10077a0fe29516|V_1bbd70af595347b88fcf3059d9e0e38e	C
```

### `MOOCQA\tuples\concept.csv`

```text
id,name
K_B树_计算机科学技术,B树
K_IP地址_计算机科学技术,IP地址
```

### `MOOCQA\tuples\course.csv`

```text
id,name
C_course-v1:McGillX+ATOC185x+2015_T1,自然灾害
C_course-v1:TsinghuaX+THESIS2015X+2015_T1,2015年清华大学研究生学位论文答辩
```

### `MOOCQA\tuples\paper.csv`

```text
id,name
P_53e9a335b7602d9702c3f01c,Multidimensional binary search trees used for associative searching
P_53e9a335b7602d9702c3f01c,Multidimensional binary search trees used for associative searching
```

### `MOOCQA\tuples\rel_concept_paper.csv`

```text
start_id,end_id
K_二分搜索_计算机科学技术,P_53e9a335b7602d9702c3f01c
K_二叉查找树_计算机科学技术,P_53e9a335b7602d9702c3f01c
```

### `MOOCQA\tuples\rel_course_concept.csv`

```text
start_id,end_id
C_course-v1:TsinghuaX+30240184_2X+sp,K_B树_计算机科学技术
C_course-v1:TsinghuaX+30240184+sp,K_B树_计算机科学技术
```

### `MOOCQA\tuples\rel_course_video.csv`

```text
start_id,end_id
C_course-v1:TsinghuaX+30240243X+sp,V_7b6411087c5b4742a3b883068c674d22
C_course-v1:TsinghuaX+30240243X+sp,V_3746851beaf34d6c88570bc03877a97c
```

### `MOOCQA\tuples\rel_field_concept.csv`

```text
start_id,end_id
K_T_数据库_计算机科学技术,K_事件检测_计算机科学技术
K_T_算术_数学,K_二进制_数学
```

### `MOOCQA\tuples\rel_prerequisite_dependency.csv`

```text
start_id,end_id
K_协议族_计算机科学技术,K_IP地址_计算机科学技术
K_域名_计算机科学技术,K_IP地址_计算机科学技术
```

### `MOOCQA\tuples\rel_school_course.csv`

```text
start_id,end_id
S_McGillX,C_course-v1:McGillX+ATOC185x+2015_T1
S_TsinghuaX,C_course-v1:TsinghuaX+THESIS2015X+2015_T1
```

### `MOOCQA\tuples\rel_school_teacher.csv`

```text
start_id,end_id
S_QLU,T_李楠
S_PekingX,T_李楠
```

### `MOOCQA\tuples\rel_teacher_course.csv`

```text
start_id,end_id
T_John Stix,C_course-v1:McGillX+ATOC185x+2015_T1
T_John Gyakum,C_course-v1:McGillX+ATOC185x+2015_T1
```

### `MOOCQA\tuples\rel_user_course.csv`

```text
start_id,end_id
U_252158,C_course-v1:McGillX+ATOC185x+2015_T1
U_8510835,C_course-v1:McGillX+ATOC185x+2015_T1
```

### `MOOCQA\tuples\rel_user_video.csv`

```text
start_id,end_id
U_2757892,V_7b6411087c5b4742a3b883068c674d22
U_9533038,V_7b6411087c5b4742a3b883068c674d22
```

### `MOOCQA\tuples\rel_video_concept.csv`

```text
start_id,end_id
V_285aea76d87a490eb4e3a9b176cbe948,K_B树_计算机科学技术
V_ef5a8a94c32b4532bf40ce5074bebe42,K_B树_计算机科学技术
```

### `MOOCQA\tuples\school.csv`

```text
id,name
S_BNU,北京师范大学
S_UQx,昆士兰大学
```

### `MOOCQA\tuples\teacher.csv`

```text
id,name
T_李楠,李楠
T_吕冀蜀,吕冀蜀
```

### `MOOCQA\tuples\user.csv`

```text
id,name
U_10384829,果芯
U_10521268,苏鸿斌
```

### `MOOCQA\tuples\video.csv`

```text
id,name
V_3c9724c39e6c4cab8dc474b93f4f6b9b,网络技术与应用第1章第1节
V_44cced710eeb4bf09beb4de81f28d2e3,网络技术与应用第2章第1节
```

### `relations\concept-field.json`

```text
K_《三国史记》_世界历史	K_T_世界历史_世界历史
K_T_世界历史_世界历史	K_T_世界历史_世界历史
K_T_古代中世纪_世界历史	K_T_世界历史_世界历史
```

### `relations\concept-paper.json`

```text
K_贪婪程序攻击_计算机科学技术	P_53e9a3c7b7602d9702cd6212
K_贪婪程序攻击_计算机科学技术	P_53e9b394b7602d9703e763a6
K_贪婪程序攻击_计算机科学技术	P_53e9b394b7602d9703e763a7
```

### `relations\course-concept.json`

```text
C_course-v1:KMUSTX+1803168+2019_T1	K_活性炭_化学
C_course-v1:KMUSTX+1803168+2019_T1	K_内切_数学
C_course-v1:KMUSTX+1803168+2019_T1	K_缺陷_管理科学技术
```

### `relations\course-video.json`

```text
C_course-v1:qhnu+20181212x+2018_T2	V_9c284584332441e7a6f9d23d3d34a2c4
C_course-v1:qhnu+20181212x+2018_T2	V_7a99fc83f4d144c4b70358a276d018b8
C_course-v1:qhnu+20181212x+2018_T2	V_53e001aa64a44de187dd40d34a943c82
```

### `relations\parent-son.json`

```text
K_T_世界历史_世界历史	K_T_古代中世纪_世界历史
K_T_古代中世纪_世界历史	K_T_东北亚_世界历史
K_T_东北亚_世界历史	K_《三国史记》_世界历史
```

### `relations\prerequisite-dependency.json`

```text
K_计算机科学_计算机科学技术	K_服务器_计算机科学技术
K_服务数据单元_计算机科学技术	K_缓存_计算机科学技术
K_代数_数学	K_对偶定理_数学
```

### `relations\school-course.json`

```text
S_BNU	C_course-v1:BNU+CSL21148501+2018_T2
S_BNU	C_course-v1:BNU+GE310141091+2019_T1
S_BNU	C_course-v1:BNU+2017112001X+2019_T1
```

### `relations\school-teacher.json`

```text
S_BNU	T_张燕
S_BNU	T_陈蒨蒨
S_BNU	T_王文周
```

### `relations\teacher-course.json`

```text
T_方维奇	C_course-v1:SPI+20170828001x+sp
T_方维奇	C_course-v1:SXPI+20170828001x+2019_T1
T_范茂魁	C_course-v1:PSFFC+2018102405X+2018_T2
```

### `relations\user-course.json`

```text
U_7001215	C_course-v1:TsinghuaX+00740043_2x_2015_T2+sp
U_7001215	C_course-v1:TsinghuaX+30240184+sp
U_7001215	C_course-v1:TsinghuaX+00740043X_2015_T2+sp
```

### `relations\user-video.json`

```text
U_7001215	V_7321f00db10b461f93039df886fe9e8f
U_7001215	V_90684a19b5df46c4a0dc35b42c999cbe
U_7001215	V_76332d32c247420db4c47bb782dd1b54
```

### `relations\video-concept.json`

```text
V_9f3cc65bd68447b3b489be6ba8510a39	K_生物合成_化学
V_9f3cc65bd68447b3b489be6ba8510a39	K_结合位点_化学
V_9f3cc65bd68447b3b489be6ba8510a39	K_遗传信息_数学
```

## Notes

- Samples are bounded so large activity and paper files are not loaded during inspection.
- File role inference uses path/name hints only. Preprocessing validates available columns and records fallbacks.
