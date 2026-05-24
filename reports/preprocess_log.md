# Preprocess Log

- `2026-05-24 14:52:23` Paper subset sampled users with stratified_user strategy and preserved complete histories before split: `10000` users, `34412` interactions.
- `2026-05-24 14:52:23` Paper subset keeps the full course table and full course-side KG where available; only user interactions are sampled.
- `2026-05-24 14:52:28` Student major, grade, interests, and career fields are absent in MOOCCube users; students were constructed from sampled interactions with empty optional fields.
- `2026-05-24 14:52:28` Missing course difficulty values are estimated from description length and concept count only; experiment popularity uses train split only.
- `2026-05-24 14:52:28` Missing tags are extracted offline from course name, description, and course-concept relations.
- `2026-05-24 14:52:28` Detected 216 concept dependency rows and stored them as concept prerequisite edges, not course prerequisites.
- `2026-05-24 14:52:29` Processed table sizes: `{"courses": 706, "students": 10000, "interactions": 34412, "kg_edges": 32931, "kg_static_edges": 13309, "kg_train_edges": 19622, "course_texts": 706, "train": 19622, "valid": 4790, "test": 10000}`.
