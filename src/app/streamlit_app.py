"""Streamlit demonstration app for LLM-SKGRec."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.config import load_config, project_path
from src.service.recommender_service import RecommenderService
from src.utils.io import ensure_parent, read_frame


config = load_config()
processed = project_path(config, "processed_dir")
reports = project_path(config, "reports_dir")
interim = project_path(config, "interim_dir")


@st.cache_resource
def service() -> RecommenderService:
    """Cache local model artifacts across reruns."""
    return RecommenderService(config)


@st.cache_data
def courses() -> pd.DataFrame:
    """Read display courses."""
    return read_frame(processed / "courses.csv")


def save_feedback(student_id: str, course_id: str, feedback: str) -> None:
    """Append local CSV feedback."""
    path = ensure_parent(interim / "user_feedback.csv")
    frame = pd.DataFrame([{"student_id": student_id, "course_id": course_id, "feedback": feedback, "created_at": datetime.now().isoformat()}])
    frame.to_csv(path, mode="a", index=False, header=not path.exists(), encoding="utf-8")


def home_page() -> None:
    """Render project overview."""
    st.title("LLM-SKGRec")
    st.write("融合大语言模型语义增强与课程知识图谱的个性化课程推荐系统")
    st.write("数据处理 -> 基础推荐 -> 学生画像与课程标签 -> 课程语义向量 -> LightGCN -> KG 特征 -> 对比对齐 -> 教师蒸馏 -> 推荐解释")
    course_count = len(courses())
    st.metric("Processed courses", course_count)
    st.code(
        "student profile + course text\n"
        "        | semantic recall\n"
        "LightGCN graph recall + course KG\n"
        "        | feature fusion\n"
        "distilled reranker -> explained Top-K",
        language="text",
    )


def input_page() -> None:
    """Collect student input and run recommendations."""
    st.header("学生信息输入")
    table = courses()
    options = table["course_name"].astype(str).head(200).tolist()
    with st.form("recommend_form"):
        major = st.text_input("专业")
        grade = st.text_input("年级")
        learned = st.multiselect("已修课程", options)
        learned_text = st.text_input("补充已修课程")
        interests = st.text_input("兴趣方向")
        career_goal = st.text_input("职业目标")
        top_k = st.slider("推荐数量", 1, 20, 10)
        submitted = st.form_submit_button("生成推荐")
    if submitted:
        extra = [value.strip() for value in learned_text.replace("，", ",").split(",") if value.strip()]
        values = {"student_id": "streamlit_demo", "major": major, "grade": grade, "history_courses": learned + extra, "interests": interests, "career_goal": career_goal}
        st.session_state["student_input"] = values
        st.session_state["result"] = service().recommend(values, top_k)
    if "result" in st.session_state:
        result = st.session_state["result"]
        st.subheader("学生画像")
        st.json(result["student_profile"])
        st.subheader("推荐结果")
        for item in result["recommendations"]:
            with st.container(border=True):
                st.markdown(f"#### {item['course_name']}")
                cols = st.columns(4)
                cols[0].metric("推荐分", f"{item['score']:.3f}")
                cols[1].metric("语义", f"{item['semantic_score']:.3f}")
                cols[2].metric("图结构", f"{item['graph_score']:.3f}")
                cols[3].metric("衔接", f"{item['prereq_score']:.3f}")
                st.write(item["reason"])
                st.write("知识点：", "，".join(item["tags"][:8]))
                if item.get("matched_tags"):
                    st.write("匹配标签：", "，".join(item["matched_tags"]))
                st.caption(f"类别 {item['category']} | 难度 {item['difficulty']} | 热度 {item['popularity']}")
                with st.expander("推荐证据"):
                    evidence = {
                        "semantic_score": item.get("semantic_score"),
                        "graph_score": item.get("graph_score"),
                        "prereq_score": item.get("prereq_score"),
                        "popularity": item.get("popularity"),
                        "matched_tags": item.get("matched_tags", []),
                        "recommendation_sources": item.get("recommendation_sources", []),
                    }
                    st.json(evidence)
                left, right = st.columns(2)
                if left.button("感兴趣", key=f"like_{item['course_id']}"):
                    save_feedback("streamlit_demo", item["course_id"], "interested")
                if right.button("不感兴趣", key=f"dislike_{item['course_id']}"):
                    save_feedback("streamlit_demo", item["course_id"], "not_interested")


def course_page() -> None:
    """Render one course detail."""
    st.header("课程详情")
    table = courses()
    name = st.selectbox("课程", table["course_name"].astype(str).tolist())
    row = table[table["course_name"].astype(str) == name].iloc[0]
    st.subheader(str(row["course_name"]))
    st.write(str(row["description"]))
    st.write("知识点：", str(row["tags"]).replace("|", "，"))
    st.write("所属类别：", row["category"])
    related = table[(table["category"] == row["category"]) & (table["course_id"] != row["course_id"])].head(8)
    st.write("相关课程")
    st.dataframe(related[["course_name", "difficulty", "popularity"]], hide_index=True, use_container_width=True)


def experiments_page() -> None:
    """Show generated CSV experiment reports."""
    st.header("实验结果")
    for title, filename in (
        ("Baseline 对比", "baseline_results.csv"),
        ("LLM-SKGRec 对比", "llm_skgrec_results.csv"),
        ("消融实验", "ablation_results.csv"),
        ("冷启动实验", "cold_start_results.csv"),
    ):
        path = reports / filename
        st.subheader(title)
        frame = read_frame(path)
        if frame.empty:
            st.info(f"{filename} 尚未生成")
            continue
        st.dataframe(frame, hide_index=True, use_container_width=True)
        metric = "ndcg" if "ndcg" in frame.columns else frame.select_dtypes("number").columns[0] if len(frame.select_dtypes("number").columns) else ""
        if metric and "model" in frame.columns:
            values = frame.copy()
            values[metric] = pd.to_numeric(values[metric], errors="coerce")
            st.bar_chart(values.dropna(subset=[metric]).set_index("model")[metric])


def main() -> None:
    """Render selected page."""
    st.set_page_config(page_title="LLM-SKGRec", layout="wide")
    page = st.sidebar.radio("页面", ["首页", "学生推荐", "课程详情", "实验结果"])
    if page == "首页":
        home_page()
    elif page == "学生推荐":
        input_page()
    elif page == "课程详情":
        course_page()
    else:
        experiments_page()


if __name__ == "__main__":
    main()
