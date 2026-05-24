# LLM-SKGRec

`LLM-SKGRec` is a CPU-runnable graduation-project implementation for personalized MOOC course recommendation with semantic enhancement, course knowledge graph features, LightGCN structure learning, contrastive alignment, teacher distillation, explanations, and a Streamlit demo.

## Method Framework

The pipeline is:

1. Inspect and adapt the downloaded MOOCCube files.
2. Normalize course, student, interaction, text, and knowledge graph tables.
3. Train Popularity, ItemCF, BPR-MF, and LightGCN baselines.
4. Build course semantic embeddings with Aliyun DashScope `text-embedding-v4` when `DASHSCOPE_API_KEY` is configured.
5. Generate student profiles, course tags, teacher scores, and explanations with `qwen3.6-plus` when the API is configured.
6. Build course KG features and prerequisite or soft concept constraints.
7. Align semantic and graph course representations with InfoNCE.
8. Train a distilled MLP reranker and serve recommendations.

## Project Structure

The main code lives in `src/`, runnable entrypoints live in `scripts/`, normalized data lives in `data/processed/`, reports live in `reports/`, and trained artifacts live in `artifacts/`.

## Environment

Python 3.10 or newer is recommended.

```bash
pip install -r requirements.txt
```

For a complete beginner-friendly Chinese setup and reproduction guide, see
[`docs/从零开始复现指南.md`](docs/从零开始复现指南.md).

The preferred semantic backend is Aliyun DashScope `text-embedding-v4`; the preferred generative/reasoning backend is `qwen3.6-plus`. The offline path falls back to local `sentence-transformers`, then TF-IDF, then hashing if no API key is configured or the embedding API fails.

## 成本感知模型路由

LLM-SKGRec 采用分层模型路由，避免把高成本大模型用于全量排序：

- `text-embedding-v4`：用于课程文本与学生画像的全量语义向量化，并写入 `data/interim/embedding_cache.jsonl`。
- `qwen3.6-flash`：默认用于批量课程标签、普通学生画像和普通推荐解释，可通过 `DASHSCOPE_CHEAP_MODEL` 替换。
- `qwen3.6-plus`：仅用于抽样 teacher scoring、高质量冷启动画像和论文案例解释，可通过 `DASHSCOPE_STRONG_MODEL` 替换。
- `heuristic teacher`：补齐大规模训练样本，与 remote LLM teacher 组成 hybrid teacher policy。
- `MLP reranker`：最终在线排序模型；在线推荐阶段不调用 `qwen3.6-plus` 决定推荐列表。

建议论文表述：

> 为兼顾推荐效果与大模型调用成本，本文采用分层模型路由策略。课程文本与学生画像统一采用 text-embedding-v4 进行语义向量化；课程标签抽取、普通学生画像与推荐解释默认采用 qwen3.6-flash；候选课程教师评分等高价值任务采用 qwen3.6-plus 在离线抽样候选集上生成教师信号，并结合启发式教师分数补全训练样本。最终在线推荐阶段不调用大语言模型进行排序，而由蒸馏后的轻量级 MLP reranker 完成 Top-K 推荐。

常用运行模式：

```bash
python scripts/run_pipeline.py --mode api_quick --clean --budget-calls 50 --preserve-cache
python scripts/run_pipeline.py --mode algorithm_full --clean --preserve-cache --budget-embedding-calls 1000
python scripts/build_llm_assets.py --asset course_tags --mode full --model-role cheap --batch-size 8 --resume --budget-calls 100
python scripts/build_llm_assets.py --asset student_profiles --mode full --user-scope cold_eval --max-users 300 --model-role cheap --resume --budget-calls 300
python scripts/build_teacher_scores.py --mode full --teacher-scope train_sample --max-users 300 --top-n 10 --batch-candidates 10 --model-role strong --resume --budget-calls 300
python scripts/train_reranker.py --mode full --teacher-policy hybrid
python scripts/evaluate_all.py --mode full
python scripts/run_ablation.py --mode full
python scripts/run_cold_start.py --mode full
python scripts/run_pipeline.py --mode full --preserve-cache --budget-calls 500 --budget-teacher-calls 300 --budget-minutes 240
```

## Data Preparation

Place MOOCCube under `data/raw/MOOCCube/` when preparing a new workspace. This repository also searches other common locations. The current workspace data is discoverable under `data/MOOCCube/MOOCCube/`.

Inspect the dataset first:

```bash
python scripts/inspect_mooccube.py
```

## Quick Run

```bash
python scripts/run_pipeline.py --mode quick
```

Quick mode samples users/interactions and uses short training runs for smoke tests and demos.
Use a clean provenance run before comparing reports:

```bash
python scripts/run_pipeline.py --mode quick --clean
```

## Full Run

```bash
python scripts/run_pipeline.py --mode full
```

Full mode keeps the normalized data as large as the local MOOCCube files allow and runs baselines, semantic artifacts, LightGCN, alignment, teacher scores, reranking, evaluation, ablation, and cold-start reports.

## Demo System

```bash
streamlit run src/app/streamlit_app.py
```

The optional API can be started with:

```bash
uvicorn src.app.api:app --reload
```

## Optional LLM Configuration

API keys are never stored in code. Configure one supported environment variable:

```bash
export DASHSCOPE_API_KEY=your_key
```

`ALIYUN_API_KEY` and `ALIYUN_DASHSCOPE_API_KEY` are also accepted. Without a key, profiles, tags, teacher scores, and explanations use deterministic offline fallbacks; embeddings fall back from `text-embedding-v4` to local models.

LLM calls are cached in `data/interim/llm_cache.jsonl`; embedding calls are cached in `data/interim/embedding_cache.jsonl`.

## Experiment Outputs

`reports/baseline_results.csv`, `reports/llm_skgrec_results.csv`, `reports/ablation_results.csv`, and `reports/cold_start_results.csv` are generated from actual runs. Chinese summaries are generated beside those CSV files. No metric file is fabricated when an upstream data or artifact stage cannot run; the report records the fallback or omission.

Quick reports are smoke-test reports only. A paper result should be regenerated in `full` mode after installing `torch`, `scikit-learn`, and `sentence-transformers`; fallback embedding or model backends are implementation fallbacks, not the final experimental backend. Each pipeline run writes `artifacts/run_manifest.json` with dataset hash, mode, dependency availability, LLM status, backend, and time.

## Common Issues

- If `sentence-transformers` cannot download a model, rerun offline. TF-IDF vectors are built automatically.
- If a MOOCCube release uses different field names, inspect `reports/data_inspection_report.md` and `reports/preprocess_log.md`; the loader records the detected fallbacks.
- For a new raw path, pass `--raw-dir` to data scripts or edit `paths.raw_search_roots` in `config.yaml`.
- CPU full training can take longer than quick mode. Start with quick mode before widening dataset limits.

## Thesis Chapter Mapping

- Dataset and preprocessing: data inspection, adaptive loader, split and negative sampling.
- Baselines: Popularity, ItemCF, BPR-MF, LightGCN.
- Proposed model: semantic profiles/tags, KG features, semantic-structure alignment, distilled reranker.
- Experiments: main comparison, ablation, cold-start analysis.
- System implementation: recommendation service, SQLite persistence, API, Streamlit pages.
